"""Mirror the Commons' open data into a Microsoft Fabric lakehouse, so it shows in the OneLake catalog.

What it does, in plain English:
  1. Finds every data file in this repository (the folders in DATA_ROOTS): CSV, JSON Lines, JSON, YAML and
     spreadsheets.
  2. Copies each file, unchanged, to the lakehouse's Files area, under Files/dq-commons/<same path>.
  3. Turns everything shaped like a table into a Delta table in the lakehouse's Tables area: each CSV and
     JSON Lines file, and each list of records inside a JSON or YAML file. Fabric lists Delta tables in the
     OneLake catalog by itself, so they can be found, used in Power BI (Direct Lake), notebooks and SQL.
  4. Writes a table called mirror_manifest: one row per file, with its size, fingerprint, the tables made
     from it, the commit it came from and when it was mirrored.

Every table is replaced on each run, so the lakehouse always matches the repository at that commit.
All values are stored as text, as the toolkit reads them; nested values are kept as JSON text. Column
names are made safe for every Fabric engine ('Baseline (%)' becomes baseline_pct); the copied files keep
the original names.
Every table has three extra columns: _source_file, _source_commit and _mirrored_at.

Run it:
  python integrations/fabric/onelake_mirror.py --local out/onelake              # a test: write to a folder
  python integrations/fabric/onelake_mirror.py --workspace <name or id> --lakehouse <name or id>

Signing in to Fabric (OneLake mode), in this order:
  - in GitHub Actions: the workflow's own identity token, swapped for an Entra ID token through a federated
    credential on an app registration (set AZURE_TENANT_ID and AZURE_CLIENT_ID). No secret is stored.
  - anywhere else: whatever azure-identity's DefaultAzureCredential finds, for example `az login`.
The identity needs the Contributor role (or higher) on the Fabric workspace.

Libraries: pip install -r integrations/fabric/requirements.txt
This repository is public and holds no personal data, so nothing private is copied.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
ONELAKE = "onelake.dfs.fabric.microsoft.com"
STORAGE_SCOPE = "https://storage.azure.com/.default"
FILES_PREFIX = "dq-commons"

# The repository's data. Code, web pages and documents are not mirrored.
DATA_ROOTS = [
    "assessments", "knowledge", "rules", "packs", "vocab", "model", "models", "examples",
    "managed-agents/scope", "analytics/powerbi/datagovuk/checks.json", "analytics/powerbi/evidence",
    "docs/conformance", "portfolio.ndl.yaml",
]
DATA_SUFFIXES = {".csv", ".jsonl", ".json", ".yaml", ".yml", ".xlsx", ".ods"}
GUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)


# ---------- 1. Find the files ----------

def data_files() -> list[Path]:
    """Tracked data files under DATA_ROOTS (git ls-files, so nothing local or ignored slips in)."""
    out = subprocess.run(["git", "ls-files", "-z", "--", *DATA_ROOTS], cwd=ROOT, capture_output=True, check=True)
    paths = [ROOT / p for p in out.stdout.decode("utf-8").split("\0") if p]
    return sorted(p for p in paths if p.suffix.lower() in DATA_SUFFIXES and p.is_file())


def commit() -> str:
    if os.environ.get("GITHUB_SHA"):
        return os.environ["GITHUB_SHA"]
    out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True)
    return out.stdout.strip() or "unknown"


# ---------- 2. Turn files into tables ----------

def table_name(rel: str, key: str = "") -> str:
    """managed-agents/scope/top-75-services.csv -> managed_agents_scope_top_75_services (Fabric-safe)."""
    stem = rel.rsplit(".", 1)[0] + (f"_{key}" if key else "")
    name = re.sub(r"[^a-z0-9]+", "_", stem.lower()).strip("_")
    return ("t_" + name if name[0].isdigit() else name)[:200]


def column_name(name: str) -> str:
    """'Baseline (%)' -> 'baseline_pct': letters, digits and underscores, which every Fabric engine accepts."""
    name = re.sub(r"[^a-z0-9]+", "_", name.lower().replace("%", " pct ")).strip("_") or "column"
    return "c_" + name if name[0].isdigit() else name


def text(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True, default=str)
    return str(value)


def records_to_rows(records: list[dict]) -> list[dict]:
    return [{str(k): text(v) for k, v in r.items()} for r in records]


def scalar_dict(data) -> bool:
    """A glossary-like mapping (for example acronym -> meaning): many keys, every value plain text."""
    return isinstance(data, dict) and len(data) >= 5 and all(not isinstance(v, (dict, list)) for v in data.values())


def tables_from(path: Path, rel: str) -> dict[str, list[dict]]:
    """The tables in one file: {table name: rows}. A file with no list of records gives none."""
    suffix = path.suffix.lower()
    raw = path.read_text(encoding="utf-8-sig") if suffix in {".csv", ".jsonl", ".json", ".yaml", ".yml"} else None
    if suffix == ".csv":
        return {table_name(rel): list(csv.DictReader(io.StringIO(raw)))}
    if suffix == ".jsonl":
        rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
        return {table_name(rel): records_to_rows([r for r in rows if isinstance(r, dict)])}
    if suffix in {".json", ".yaml", ".yml"}:
        data = json.loads(raw) if suffix == ".json" else yaml.safe_load(raw)
        out = {}
        if isinstance(data, list) and data and all(isinstance(r, dict) for r in data):
            out[table_name(rel)] = records_to_rows(data)
        elif scalar_dict(data):
            out[table_name(rel)] = [{"key": str(k), "value": text(v)} for k, v in data.items()]
        elif isinstance(data, dict):
            for key, value in data.items():
                if isinstance(value, list) and value and all(isinstance(r, dict) for r in value):
                    out[table_name(rel, str(key))] = records_to_rows(value)
                elif scalar_dict(value):
                    out[table_name(rel, str(key))] = [{"key": str(k), "value": text(v)} for k, v in value.items()]
        return out
    return {}  # spreadsheets are copied as files only


def to_arrow(rows: list[dict], extra: dict):
    import pyarrow as pa
    columns: list[str] = []
    for r in rows:
        columns += [c for c in r if c not in columns]
    data, used = {}, set(extra)
    for c in columns:
        safe = column_name(c)
        while safe in used:  # two names that clean up the same: keep both
            safe += "_2"
        used.add(safe)
        data[safe] = [r.get(c) for r in rows]
    data.update({k: [v] * len(rows) for k, v in extra.items()})
    return pa.table({c: pa.array(v, type=pa.string()) for c, v in data.items()})


# ---------- 3. Where to write ----------

class Target:
    """The lakehouse (OneLake) or a local folder laid out the same way: Files/ and Tables/."""

    def __init__(self, local: str | None, workspace: str | None, lakehouse: str | None):
        self.local = Path(local).resolve() if local else None
        self.workspace, self.lakehouse = workspace, lakehouse
        self.token = None if self.local else storage_token()
        item = lakehouse if lakehouse and GUID.match(lakehouse) else f"{lakehouse}.Lakehouse"
        self.item = item

    def table_uri(self, name: str) -> str:
        if self.local:
            return str(self.local / "Tables" / name)
        return f"abfss://{self.workspace}@{ONELAKE}/{self.item}/Tables/{name}"

    def storage_options(self) -> dict | None:
        return None if self.local else {"bearer_token": self.token, "use_fabric_endpoint": "true"}

    def write_table(self, name: str, table) -> None:
        from deltalake import write_deltalake
        write_deltalake(self.table_uri(name), table, mode="overwrite", schema_mode="overwrite",
                        storage_options=self.storage_options())

    def write_file(self, rel: str, data: bytes) -> None:
        if self.local:
            target = self.local / "Files" / FILES_PREFIX / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            return
        from azure.storage.filedatalake import DataLakeServiceClient
        if not hasattr(self, "_fs"):
            service = DataLakeServiceClient(f"https://{ONELAKE}", credential=StaticToken(self.token))
            self._fs = service.get_file_system_client(self.workspace)
        self._fs.get_file_client(f"{self.item}/Files/{FILES_PREFIX}/{rel}").upload_data(data, overwrite=True)


class StaticToken:
    """Hands an already-fetched Entra ID token to the Azure Storage client."""

    def __init__(self, token: str):
        from azure.core.credentials import AccessToken
        self._token = AccessToken(token, int(dt.datetime.now(dt.timezone.utc).timestamp()) + 3000)

    def get_token(self, *_scopes, **_kwargs):
        return self._token


def storage_token() -> str:
    """An Entra ID token for OneLake: GitHub's identity token through a federated credential, or azure-identity."""
    if os.environ.get("ACTIONS_ID_TOKEN_REQUEST_URL") and os.environ.get("AZURE_CLIENT_ID"):
        from azure.identity import ClientAssertionCredential

        def github_token() -> str:
            url = os.environ["ACTIONS_ID_TOKEN_REQUEST_URL"] + "&audience=api://AzureADTokenExchange"
            req = urllib.request.Request(url, headers={"Authorization": "Bearer " + os.environ["ACTIONS_ID_TOKEN_REQUEST_TOKEN"]})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.load(r)["value"]

        cred = ClientAssertionCredential(os.environ["AZURE_TENANT_ID"], os.environ["AZURE_CLIENT_ID"], github_token)
    else:
        from azure.identity import DefaultAzureCredential
        cred = DefaultAzureCredential(exclude_interactive_browser_credential=True)
    return cred.get_token(STORAGE_SCOPE).token


# ---------- 4. Run ----------

def mirror(target: Target, files: list[Path] | None = None) -> dict:
    files = files if files is not None else data_files()
    sha, now = commit(), dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    manifest, written = [], {}
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        data = path.read_bytes()
        target.write_file(rel, data)
        try:
            tables = tables_from(path, rel)
            problem = ""
        except (ValueError, yaml.YAMLError, UnicodeDecodeError) as e:
            tables, problem = {}, f"not read as a table: {type(e).__name__}"
        made = []
        for name, rows in tables.items():
            if not rows:
                continue
            if name in written:  # two files would make the same name: keep both
                name = f"{name}_{hashlib.sha1(rel.encode(), usedforsecurity=False).hexdigest()[:6]}"
            target.write_table(name, to_arrow(rows, {"_source_file": rel, "_source_commit": sha, "_mirrored_at": now}))
            written[name] = len(rows)
            made.append(name)
        manifest.append({"path": rel, "bytes": str(len(data)), "sha256": hashlib.sha256(data).hexdigest(),
                         "files_path": f"Files/{FILES_PREFIX}/{rel}", "tables": ";".join(made), "note": problem})
    target.write_table("mirror_manifest", to_arrow(manifest, {"_source_commit": sha, "_mirrored_at": now}))
    return {"files": len(files), "tables": len(written) + 1, "rows": sum(written.values()), "commit": sha}


def main() -> None:
    p = argparse.ArgumentParser(description="Mirror the Commons' open data into a Fabric lakehouse (OneLake).")
    p.add_argument("--local", help="write to this folder instead of OneLake (a test run)")
    p.add_argument("--workspace", default=os.environ.get("FABRIC_WORKSPACE"), help="Fabric workspace name or id")
    p.add_argument("--lakehouse", default=os.environ.get("FABRIC_LAKEHOUSE"), help="lakehouse name or id")
    args = p.parse_args()
    if not args.local and not (args.workspace and args.lakehouse):
        sys.exit("Give --local <folder>, or --workspace and --lakehouse (or set FABRIC_WORKSPACE and FABRIC_LAKEHOUSE).")
    result = mirror(Target(args.local, args.workspace, args.lakehouse))
    where = args.local or f"{args.workspace}/{args.lakehouse}"
    print(f"Mirrored {result['files']} files and {result['tables']} tables ({result['rows']} rows) "
          f"from commit {result['commit'][:7]} to {where}")


if __name__ == "__main__":
    main()
