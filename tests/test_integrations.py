"""GitHub, Jira and Confluence provisioning: config, dry runs, payloads and Markdown conversion."""
import io
import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import publish_confluence as pc  # noqa: E402
import sync_backlog as sb  # noqa: E402


class Integrations(unittest.TestCase):
    def test_config_and_templates(self):
        cfg = sb.config()
        self.assertEqual(cfg["jira"]["epic"], "XDMH-210")
        for f in (ROOT / ".github" / "ISSUE_TEMPLATE").glob("*.yml"):
            yaml.safe_load(f.read_text(encoding="utf-8"))
        for w in ("backlog-sync.yml", "docs-to-confluence.yml"):
            wf = yaml.safe_load((ROOT / ".github" / "workflows" / w).read_text(encoding="utf-8"))
            self.assertIn("jobs", wf)

    def test_jira_payload_and_create(self):
        p = sb.jira_payload(sb.config(), "Add a value set", "Detail", "https://github.com/x/y/issues/1")
        self.assertEqual(p["fields"]["parent"]["key"], "XDMH-210")
        self.assertEqual(p["fields"]["project"]["key"], "XDMH")
        seen = {}

        class Resp(io.BytesIO):
            def __enter__(self): return self
            def __exit__(self, *a): return False

        def opener(req, timeout=None):
            seen["url"], seen["auth"] = req.full_url, req.headers["Authorization"]
            return Resp(json.dumps({"key": "XDMH-999"}).encode())

        env = {"JIRA_BASE_URL": "https://example.atlassian.net", "JIRA_EMAIL": "a@example.org", "JIRA_API_TOKEN": "t"}
        old = {k: os.environ.get(k) for k in env}
        os.environ.update(env)
        try:
            self.assertEqual(sb.create(p, opener), "XDMH-999")
        finally:
            for k, v in old.items():
                os.environ.pop(k, None) if v is None else os.environ.__setitem__(k, v)
        self.assertEqual(seen["url"], "https://example.atlassian.net/rest/api/3/issue")
        self.assertTrue(seen["auth"].startswith("Basic "))

    def test_dry_runs_without_secrets(self):
        env = {k: v for k, v in os.environ.items() if not k.startswith(("JIRA_", "CONFLUENCE_"))}
        r = subprocess.run([sys.executable, "scripts/sync_backlog.py", "--title", "t"], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0)
        self.assertIn("Dry run", r.stdout)
        r = subprocess.run([sys.executable, "scripts/publish_confluence.py"], cwd=ROOT, env=env, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_markdown_to_storage(self):
        s = pc.md_to_storage("# Title\n\nSome **bold** and `code` and [link](https://x.org).\n\n- a\n- b\n\n| A | B |\n|---|---|\n| 1 | 2 |\n\n```\nx < y\n```\n")
        for frag in ("<h1>Title</h1>", "<strong>bold</strong>", "<code>code</code>", '<a href="https://x.org">link</a>',
                     "<ul><li>a</li><li>b</li></ul>", "<th>A</th>", "<td>2</td>", "CDATA[x < y]"):
            self.assertIn(frag, s)


if __name__ == "__main__":
    unittest.main()


class HttpApiLogic(unittest.TestCase):
    """integrations/http-api/function_app.py check(): runs without Azure, and never returns example values (issue #9)."""

    def test_check_strips_examples(self):
        import importlib.util
        import sys
        import types
        sys.modules.setdefault("azure", types.ModuleType("azure"))
        fake = types.ModuleType("azure.functions")
        fake.FunctionApp = lambda **k: types.SimpleNamespace(route=lambda **kw: (lambda f: f))
        fake.AuthLevel = types.SimpleNamespace(FUNCTION="function")
        fake.HttpRequest = fake.HttpResponse = object
        sys.modules["azure.functions"] = fake
        path = Path(__file__).resolve().parent.parent / "integrations" / "http-api" / "function_app.py"
        spec = importlib.util.spec_from_file_location("function_app", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        res = mod.check({"csv": "id,v\n1,10\n2,\n3,12\n", "rules": "asset: {id: t}\nrules:\n  - {id: R1, check: not_null, column: v}\n",
                         "as_of": "2026-11-03"})
        self.assertEqual(res["rules_total"], 1)
        self.assertNotIn("examples", res["results"][0])


class OneLakeMirror(unittest.TestCase):
    """integrations/fabric/onelake_mirror.py: file discovery, table shaping, names, and a local lakehouse run."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "integrations" / "fabric"))
        import onelake_mirror
        cls.m = onelake_mirror

    def test_names_are_fabric_safe(self):
        self.assertEqual(self.m.table_name("managed-agents/scope/top-75-services.csv"), "managed_agents_scope_top_75_services")
        self.assertEqual(self.m.table_name("knowledge/vendors.yaml", "vendors"), "knowledge_vendors_vendors")
        self.assertEqual(self.m.column_name("Baseline (%)"), "baseline_pct")
        self.assertEqual(self.m.column_name("2024 value"), "c_2024_value")

    def test_finds_the_scope_lists_and_no_code(self):
        rels = {p.relative_to(ROOT).as_posix() for p in self.m.data_files()}
        self.assertIn("managed-agents/scope/top-75-services.csv", rels)
        self.assertFalse(any(r.endswith((".py", ".md", ".html")) for r in rels))

    def test_tables_from_yaml_csv_and_glossaries(self):
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            y = Path(d) / "k.yaml"
            y.write_text("review: {by: x}\nitems:\n  - {id: a, tags: [1, 2]}\n  - {id: b}\nterms: {A: one, B: two, C: three, D: four, E: five}\n", encoding="utf-8")
            t = self.m.tables_from(y, "knowledge/k.yaml")
            self.assertEqual(sorted(t), ["knowledge_k_items", "knowledge_k_terms"])
            self.assertEqual(t["knowledge_k_items"][0]["tags"], "[1, 2]")
            self.assertEqual(t["knowledge_k_terms"][0], {"key": "A", "value": "one"})
            c = Path(d) / "c.csv"
            c.write_text("Rule ID,Pass (%)\nR1,90\n", encoding="utf-8")
            self.assertEqual(self.m.tables_from(c, "x/c.csv"), {"x_c": [{"Rule ID": "R1", "Pass (%)": "90"}]})

    def test_local_run_writes_files_tables_and_manifest(self):
        try:
            from deltalake import DeltaTable
        except ImportError:
            self.skipTest("deltalake not installed (integrations/fabric/requirements.txt)")
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            files = [ROOT / "managed-agents" / "scope" / "top-75-services.csv", ROOT / "knowledge" / "vendors.yaml"]
            result = self.m.mirror(self.m.Target(d, None, None), files)
            self.assertEqual(result["files"], 2)
            self.assertTrue((Path(d) / "Files" / "dq-commons" / "knowledge" / "vendors.yaml").exists())
            top = DeltaTable(str(Path(d) / "Tables" / "managed_agents_scope_top_75_services")).to_pyarrow_table()
            self.assertEqual(top.num_rows, 75)
            self.assertIn("_source_commit", top.column_names)
            manifest = DeltaTable(str(Path(d) / "Tables" / "mirror_manifest")).to_pyarrow_table().to_pylist()
            self.assertEqual({r["path"] for r in manifest}, {"managed-agents/scope/top-75-services.csv", "knowledge/vendors.yaml"})

    def test_workflow_is_least_privilege_and_switched_off_until_configured(self):
        wf = yaml.safe_load((ROOT / ".github" / "workflows" / "onelake-mirror.yml").read_text(encoding="utf-8"))
        self.assertEqual(wf["permissions"], {"contents": "read"})
        job = wf["jobs"]["mirror"]
        self.assertEqual(job["permissions"], {"contents": "read", "id-token": "write"})
        self.assertIn("vars.FABRIC_WORKSPACE != ''", job["if"])
