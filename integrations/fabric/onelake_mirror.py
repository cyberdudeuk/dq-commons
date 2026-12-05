"""Mirror a repository's open data into a Microsoft Fabric lakehouse, so it shows in the OneLake catalog.

One script for every repository that opts in (dq-commons, opengovernment-uk, github-repos-asset-catalogue,
...). Each repository says what to mirror in a small file at its root, `.onelake-mirror.yaml`:

    name: dq-commons            # its folder in the lakehouse: Files/dq-commons/...
    table_prefix: dq_commons    # starts every table name, so repositories never collide in one lakehouse
    include: [assessments, knowledge, portfolio.ndl.yaml]   # folders or files (tracked by git)
    exclude: ["**/fixtures/**"]                             # optional patterns to leave out
    licence: CC BY 4.0                                      # optional, recorded with every file; or a list,
                                                            # where the last matching path wins (as in REUSE):
    #   - {path: "**", licence: CC BY 4.0}
    #   - {path: "sources/**", licence: OGL-UK-3.0}

What it does, in plain English:
  1. Finds every data file the config includes: CSV, JSON Lines, JSON, JSON-LD, GeoJSON, YAML, XML, Turtle,
     spreadsheets and Parquet. Only files tracked by git, so nothing local or private slips in.
  2. Copies each file, unchanged, to the lakehouse's Files area, under Files/<name>/<same path>.
  3. Turns everything shaped like a table into a Delta table: each CSV and JSON Lines file, and each list of
     records inside a JSON or YAML file (and glossary-like lists of terms). Fabric lists Delta tables in the
     OneLake catalog by itself, so they can be found and used in Power BI (Direct Lake), notebooks and SQL.
  4. Writes <prefix>_mirror_manifest: one row per file, with its size, fingerprint, licence, the tables made
     from it, the commit it came from and when it was mirrored.
  5. Removes tables it made on an earlier run for files that are gone. It only ever removes tables listed in
     its own previous manifest, never anything else in the lakehouse.

Every table is replaced on each run, so the lakehouse matches the repository at that commit. Values are
stored as text, as the toolkit reads them; nested values are kept as JSON text. Column names are made safe
for every Fabric engine ('Baseline (%)' becomes baseline_pct); the copied files keep the original names.
Every table has three extra columns: _source_file, _source_commit and _mirrored_at.

Run it from the repository to mirror (or pass --repo):
  python <dq-commons>/integrations/fabric/onelake_mirror.py --local out/onelake          # a test: a folder
  python <dq-commons>/integrations/fabric/onelake_mirror.py --workspace <name or id> --lakehouse <name or id>

Signing in to Fabric (OneLake mode), in this order:
  - in GitHub Actions: the workflow's own identity token, swapped for an Entra ID token through a federated
    credential on an app registration (set AZURE_TENANT_ID and AZURE_CLIENT_ID). No secret is stored.
  - anywhere else: whatever azure-identity's DefaultAzureCredential finds, for example `az login`.
The identity needs the Contributor role (or higher) on the Fabric workspace.

Libraries: pip install -r integrations/fabric/requirements.txt
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import fnmatch
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from pathlib import Path

import yaml

ONELAKE = "onelake.dfs.fabric.microsoft.com"
STORAGE_SCOPE = "https://storage.azure.com/.default"
CONFIG = ".onelake-mirror.yaml"
DATA_SUFFIXES = {".csv", ".jsonl", ".json", ".jsonld", ".geojson", ".yaml", ".yml", ".xml", ".ttl",
                 ".xlsx", ".ods", ".parquet"}
TEXT_TABLE_SUFFIXES = {".csv", ".jsonl", ".json", ".jsonld", ".geojson", ".yaml", ".yml"}
GUID = re.compile(r"^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$", re.I)


# ---------- 1. What to mirror ----------

def repo_root(path: str | None) -> Path:
    if path:
        return Path(path).resolve()
    out = subprocess.run(["git", "rev-parse", "--show-toplevel"], capture_output=True, text=True, check=True)
    return Path(out.stdout.strip())


def load_config(root: Path) -> dict:
    cfg_path = root / CONFIG
    if not cfg_path.exists():
        sys.exit(f"{cfg_path} is missing: it says what to mirror (see this script's opening notes).")
    cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
    for key in ("name", "table_prefix", "include"):
        if not cfg.get(key):
            sys.exit(f"{CONFIG} needs '{key}'.")
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", cfg["name"]):
        sys.exit(f"{CONFIG}: 'name' may use letters, digits, dots, dashes and underscores only.")
    cfg["table_prefix"] = re.sub(r"[^a-z0-9]+", "_", cfg["table_prefix"].lower()).strip("_")
    cfg.setdefault("exclude", [])
    cfg.setdefault("licence", "")
    return cfg


def data_files(root: Path, cfg: dict) -> list[Path]:
    out = subprocess.run(["git", "ls-files", "-z", "--", *cfg["include"]], cwd=root, capture_output=True, check=True)
    rels = [p for p in out.stdout.decode("utf-8").split("\0") if p]
    rels = [r for r in rels if not any(fnmatch.fnmatch(r, pat) for pat in cfg["exclude"])]
    return sorted(root / r for r in rels if Path(r).suffix.lower() in DATA_SUFFIXES and (root / r).is_file())


def licence_for(rel: str, licence) -> str:
    """The licence recorded for a file: a plain string, or the last {path, licence} entry whose path matches."""
    if isinstance(licence, str):
        return licence
    found = ""
    for entry in licence or []:
        if fnmatch.fnmatch(rel, entry["path"]):
            found = entry["licence"]
    return found


def commit(root: Path) -> str:
    if os.environ.get("GITHUB_SHA") and Path(os.environ.get("GITHUB_WORKSPACE", "")).resolve() == root:
        return os.environ["GITHUB_SHA"]
    out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True)
    return out.stdout.strip() or "unknown"


# ---------- 2. Turn files into tables ----------

def table_name(rel: str, key: str = "", prefix: str = "") -> str:
    """managed-agents/scope/top-75-services.csv -> <prefix>_managed_agents_scope_top_75_services."""
    stem = rel.rsplit(".", 1)[0] + (f"_{key}" if key else "")
    name = re.sub(r"[^a-z0-9]+", "_", stem.lower()).strip("_")
    name = f"{prefix}_{name}" if prefix else name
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


def json_lines(raw: str) -> list[dict]:
    rows = [json.loads(line) for line in raw.splitlines() if line.strip()]
    return records_to_rows([r for r in rows if isinstance(r, dict)])


def record_list(value) -> bool:
    return isinstance(value, list) and bool(value) and all(isinstance(r, dict) for r in value)


def scalar_dict(data) -> bool:
    """A glossary-like mapping (for example acronym -> meaning): many keys, every value plain text."""
    return isinstance(data, dict) and len(data) >= 5 and all(not isinstance(v, (dict, list)) for v in data.values())


def tables_from(path: Path, rel: str, prefix: str = "") -> dict[str, list[dict]]:
    """The tables in one file: {table name: rows}. A file with no list of records gives none."""
    suffix = path.suffix.lower()
    if suffix not in TEXT_TABLE_SUFFIXES:
        return {}  # spreadsheets, Parquet, XML and Turtle are copied as files only
    raw = path.read_text(encoding="utf-8-sig")
    if suffix == ".csv":
        return {table_name(rel, prefix=prefix): list(csv.DictReader(io.StringIO(raw)))}
    if suffix == ".jsonl":
        return {table_name(rel, prefix=prefix): json_lines(raw)}
    if suffix in {".yaml", ".yml"}:
        data = yaml.safe_load(raw)
    else:
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as e:
            if "Extra data" not in str(e):
                raise
            return {table_name(rel, prefix=prefix): json_lines(raw)}  # one record per line, named .json
                                                                      # (for example FollowTheMoney exports)
    out = {}
    if record_list(data):
        out[table_name(rel, prefix=prefix)] = records_to_rows(data)
    elif scalar_dict(data):
        out[table_name(rel, prefix=prefix)] = [{"key": str(k), "value": text(v)} for k, v in data.items()]
    elif isinstance(data, dict):
        for key, value in data.items():
            if record_list(value):
                out[table_name(rel, str(key), prefix)] = records_to_rows(value)
            elif scalar_dict(value):
                out[table_name(rel, str(key), prefix)] = [{"key": str(k), "value": text(v)} for k, v in value.items()]
    return out


def to_arrow(rows: list[dict], extra: dict):
    import pyarrow as pa
    columns: list[str] = []
    seen: set[str] = set()
    for r in rows:
        for c in r:
            if c not in seen:
                seen.add(c)
                columns.append(c)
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
        self.item = lakehouse if lakehouse and GUID.match(lakehouse) else f"{lakehouse}.Lakehouse"
        self._fs = None

    def table_uri(self, name: str) -> str:
        if self.local:
            return str(self.local / "Tables" / name)
        return f"abfss://{self.workspace}@{ONELAKE}/{self.item}/Tables/{name}"

    def storage_options(self) -> dict | None:
        return None if self.local else {"bearer_token": self.token, "use_fabric_endpoint": "true"}

    def filesystem(self):
        if self._fs is None:
            from azure.storage.filedatalake import DataLakeServiceClient
            service = DataLakeServiceClient(f"https://{ONELAKE}", credential=StaticToken(self.token))
            self._fs = service.get_file_system_client(self.workspace)
        return self._fs

    def write_table(self, name: str, table) -> None:
        from deltalake import write_deltalake
        write_deltalake(self.table_uri(name), table, mode="overwrite", schema_mode="overwrite",
                        storage_options=self.storage_options())

    def read_column(self, name: str, column: str) -> list[str]:
        """One column of a table, or nothing if the table doesn't exist yet."""
        try:
            from deltalake import DeltaTable
            dataset = DeltaTable(self.table_uri(name), storage_options=self.storage_options()).to_pyarrow_dataset()
            return [v for v in dataset.to_table(columns=[column]).column(column).to_pylist() if v]
        except Exception:  # noqa: BLE001 - first run, or an older manifest without the column
            return []

    def delete_table(self, name: str) -> None:
        if self.local:
            shutil.rmtree(self.local / "Tables" / name, ignore_errors=True)
        else:
            self.filesystem().get_directory_client(f"{self.item}/Tables/{name}").delete_directory()

    def write_file(self, folder: str, rel: str, data: bytes) -> None:
        if self.local:
            target = self.local / "Files" / folder / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
            return
        self.filesystem().get_file_client(f"{self.item}/Files/{folder}/{rel}").upload_data(data, overwrite=True)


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

def mirror(target: Target, root: Path, cfg: dict, files: list[Path] | None = None) -> dict:
    files = files if files is not None else data_files(root, cfg)
    prefix, folder = cfg["table_prefix"], cfg["name"]
    manifest_name = f"{prefix}_mirror_manifest"
    previous = {t for cell in target.read_column(manifest_name, "tables") for t in cell.split(";") if t}
    sha, now = commit(root), dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    manifest, written = [], {}
    for path in files:
        rel = path.relative_to(root).as_posix()
        data = path.read_bytes()
        target.write_file(folder, rel, data)
        try:
            tables, problem = tables_from(path, rel, prefix), ""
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
        manifest.append({"repository": folder, "path": rel, "bytes": str(len(data)),
                         "sha256": hashlib.sha256(data).hexdigest(), "licence": licence_for(rel, cfg["licence"]),
                         "files_path": f"Files/{folder}/{rel}", "tables": ";".join(made), "note": problem})
    target.write_table(manifest_name, to_arrow(manifest, {"_source_commit": sha, "_mirrored_at": now}))
    removed = sorted(t for t in previous - set(written) if t.startswith(prefix + "_") and t != manifest_name)
    for name in removed:
        target.delete_table(name)
    return {"files": len(files), "tables": len(written) + 1, "rows": sum(written.values()), "removed": removed,
            "commit": sha, "name": folder}


def main() -> None:
    p = argparse.ArgumentParser(description="Mirror a repository's open data into a Fabric lakehouse (OneLake).")
    p.add_argument("--repo", help="the repository to mirror (default: the git repository you are in)")
    p.add_argument("--local", help="write to this folder instead of OneLake (a test run)")
    p.add_argument("--workspace", default=os.environ.get("FABRIC_WORKSPACE"), help="Fabric workspace name or id")
    p.add_argument("--lakehouse", default=os.environ.get("FABRIC_LAKEHOUSE"), help="lakehouse name or id")
    args = p.parse_args()
    if not args.local and not (args.workspace and args.lakehouse):
        sys.exit("Give --local <folder>, or --workspace and --lakehouse (or set FABRIC_WORKSPACE and FABRIC_LAKEHOUSE).")
    root = repo_root(args.repo)
    result = mirror(Target(args.local, args.workspace, args.lakehouse), root, load_config(root))
    where = args.local or f"{args.workspace}/{args.lakehouse}"
    print(f"Mirrored {result['name']}: {result['files']} files and {result['tables']} tables ({result['rows']} rows) "
          f"from commit {result['commit'][:7]} to {where}"
          + (f"; removed {len(result['removed'])} tables for files that are gone" if result["removed"] else ""))


if __name__ == "__main__":
    main()
