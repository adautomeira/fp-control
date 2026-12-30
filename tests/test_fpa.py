"""Regression tests for assets/fpa.py — run with: python3 -m unittest discover tests"""
import ast
import contextlib
import copy
import io
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "assets"))
import fpa  # noqa: E402

DEV = ROOT / "examples" / "bookshop.fpa.yaml"
ENH = ROOT / "examples" / "bookshop-enhancement-2026-09-20.fpa.yaml"


def find_scripts():
    """Commands for the report scripts that run here: bash, Windows PowerShell 5.1, PowerShell 7."""
    sh, ps1 = str(ROOT / "assets" / "fpa.sh"), str(ROOT / "assets" / "fpa.ps1")
    ps_args = ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", ps1]
    commands = {"bash": ["bash", sh], "powershell": ["powershell", *ps_args], "pwsh": ["pwsh", *ps_args]}
    # Run each one: on Windows, `bash` may be the WSL launcher, which cannot open Windows paths.
    return {name: command for name, command in commands.items()
            if shutil.which(name) and subprocess.run([*command, "--help"], capture_output=True).returncode == 0}


SCRIPTS = find_scripts()
needs_script = unittest.skipUnless(SCRIPTS, "no report script runs here")
print("Report scripts tested:", ", ".join(SCRIPTS) or "none", file=sys.stderr)


def check(data=None, text=None):
    """Run `fpa.py check` on a dict or raw YAML text; return (exit code, output)."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "case.fpa.yaml"
        path.write_text(text if text is not None else "---\n" + yaml.safe_dump(data, sort_keys=False, allow_unicode=True), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = fpa.main(["check", str(path)])
        return code, out.getvalue()


def load(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


class TablesTest(unittest.TestCase):
    def test_eiq_uses_eo_matrix(self):
        # FTR 2, DET 5: EO/EQ matrix → Low; the EI matrix would give Avg
        self.assertEqual(fpa.classify("eiq", 2, 5), ("Low", 3))
        self.assertEqual(fpa.classify("ei", 2, 5), ("Avg", 4))
        self.assertEqual(fpa.classify("eiq", 3, 12), ("Avg", 4))

    def test_boundaries(self):
        self.assertEqual(fpa.classify("ilf", 1, 50), ("Low", 7))
        self.assertEqual(fpa.classify("ilf", 2, 51), ("High", 15))
        self.assertEqual(fpa.classify("eif", 6, 19), ("Avg", 7))
        self.assertEqual(fpa.classify("eo", 4, 20), ("High", 7))
        self.assertEqual(fpa.classify("ei", 0, 16), ("Avg", 4))


class ExamplesTest(unittest.TestCase):
    def test_examples_are_clean(self):
        for path in (DEV, ENH):
            code, out = check(text=path.read_text(encoding="utf-8"))
            self.assertEqual(code, 0, out)
            self.assertIn("OK", out)


class DevChecksTest(unittest.TestCase):
    def test_wrong_complexity_is_an_error(self):
        d = load(DEV)
        d["eiq"][1].update(complexity="High", fp=6)   # View Order: FTR 2, DET 12 → Avg/4
        d["ufp"] = 66
        code, out = check(d)
        self.assertEqual(code, 1)
        self.assertIn("View Order", out)

    def test_ufp_total_mismatch(self):
        d = load(DEV)
        d["ufp"] = 65
        code, out = check(d)
        self.assertEqual(code, 1)
        self.assertIn("ufp: stored 65, recomputed 64", out)

    def test_duplicate_id_and_name(self):
        d = load(DEV)
        d["ei"][1]["id"] = "ei-01"
        d["ei"][2]["name"] = "Create Book"
        code, out = check(d)
        self.assertIn("duplicate id 'ei-01'", out)
        self.assertIn("duplicate EI name 'Create Book'", out)

    def test_trailing_document_marker_warns(self):
        code, out = check(text=DEV.read_text(encoding="utf-8") + "---\n")
        self.assertEqual(code, 0)
        self.assertIn("ends with '---'", out)

    def test_afp_rounding(self):
        d = load(DEV)
        d["afp"]["afp"] = 65.92
        code, out = check(d)
        self.assertIn("AFP afp: stored 65.92, recomputed 66", out)

    def test_partial_checkpoint_is_not_an_error(self):
        d = load(DEV)
        for t in ("eo", "eiq"):
            del d[t]
        d.update(status="partial", counted_types=["ilf", "eif", "ei"], ufp=44)
        d.pop("afp"); d.pop("effort")
        code, out = check(d)
        self.assertEqual(code, 0, out)
        self.assertIn("partial count", out)


class EnhChecksTest(unittest.TestCase):
    def test_efp_includes_deletions(self):
        d = load(ENH)
        d["efp"] = 23   # ADD + CHG after + CFP, without DEL — the 1.1 mistake
        code, out = check(d)
        self.assertIn("efp: stored 23, recomputed 28", out)

    def test_legacy_defp_is_explained(self):
        d = load(ENH)
        d["fp_control"] = "1.1"
        d.pop("efp")
        d["defp"] = 20
        for k, rate in (("optimistic", 8), ("typical", 14), ("conservative", 20)):
            d["effort"][k]["total_hours"] = 20 * rate
        code, out = check(d)
        self.assertIn("excluded deletions", out)
        self.assertIn("computed from the 1.1 defp", out)
        self.assertNotIn("ERROR  effort", out)

    def test_del_must_exist_in_baseline(self):
        d = load(ENH)
        d["del"]["eif"][0].update(id="eif-09", name="Ghost Feed")
        code, out = check(d)
        self.assertIn("'Ghost Feed' (eif-09) is not in baseline_functions", out)

    def test_add_duplicating_baseline(self):
        d = load(ENH)
        d["add"]["ei"].append({"id": "ei-07", "name": "Place Order", "ftr": 3, "det": 10, "complexity": "High", "fp": 6})
        code, out = check(d)
        self.assertIn("'Place Order' already exists in the baseline", out)

    def test_updated_functions_required_and_summed(self):
        d = load(ENH)
        broken = copy.deepcopy(d)
        broken["updated_functions"]["ilf"].pop()
        self.assertIn("updated_functions (sum)", check(broken)[1])
        d.pop("updated_functions")
        self.assertIn("updated_functions missing", check(d)[1])

    def test_efp_adjusted(self):
        d = load(ENH)
        d["afp"]["efp_adjusted"] = 28
        self.assertIn("afp.efp_adjusted: stored 28, recomputed 29", check(d)[1])

    def type_change(self):
        """The example with one more change: eiq-02 (View Order, 4 FP) starts showing a calculated total, so it becomes an EO."""
        d = load(ENH)
        d["chg"]["eo"].append({"id": "eiq-02", "name": "View Order", "type_changed_from": "eiq", "before": {"fp": 4},
                               "after": {"ftr": 2, "det": 13, "complexity": "Avg", "fp": 5}})
        moved = d["updated_functions"]["eiq"].pop(1)
        d["updated_functions"]["eo"].append(dict(moved, fp=5))
        d.update(efp=33, updated_ufp=75)
        d.pop("afp"); d.pop("effort")
        return d

    def test_type_change(self):
        code, out = check(self.type_change())
        self.assertEqual(code, 0, out)
        self.assertIn("efp 33, updated_ufp 75", out)
        self.assertIn("OK", out)

    def test_type_change_must_name_the_old_type(self):
        d = self.type_change()
        del d["chg"]["eo"][1]["type_changed_from"]
        self.assertIn("EO 'View Order' (eiq-02) is not in baseline_functions", check(d)[1])
        d["chg"]["eo"][1]["type_changed_from"] = "ei"
        self.assertIn("EI 'View Order' (eiq-02) is not in baseline_functions", check(d)[1])

    def test_type_change_stays_within_data_or_transactions(self):
        for old in ("ilf", "eo", "report"):
            d = self.type_change()
            d["chg"]["eo"][1]["type_changed_from"] = old
            self.assertIn(f"'View Order': type_changed_from '{old}' must be a different type", check(d)[1])

    def test_type_change_moves_in_updated_functions(self):
        d = self.type_change()
        d["updated_functions"]["eiq"].append(d["updated_functions"]["eo"].pop())
        self.assertIn("'View Order' (eiq-02) must be listed under EO", check(d)[1])


class ReportTest(unittest.TestCase):
    TEMPLATE = (ROOT / "assets" / "fp-report.html").read_text(encoding="utf-8")

    def build(self, src, *opts):
        """Build a report with every script that runs here, require identical output, and return it."""
        reports = {}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "out.html"
            for name, command in SCRIPTS.items():
                subprocess.run([*command, "report", str(src), "-o", str(out), *opts], check=True, capture_output=True)
                reports[name] = out.read_text(encoding="utf-8")
        first = next(iter(reports))
        for name, html in reports.items():
            self.assertEqual(html, reports[first], f"{name} differs from {first}: {src.name} {opts}")
        return reports[first]

    @needs_script
    def test_report_is_template_options_and_yaml(self):
        cases = {(): '{"lang":"en"}',
                 ("--lang", "pt-BR", "--accent-dark", "#818CF8", "--accent", "#0f766e", "--theme", "dark"):
                     '{"lang":"pt-BR","style":{"theme":"dark","accent":"#0f766e","accent_dark":"#818CF8"}}'}
        for src in (DEV, ENH):
            for opts, options in cases.items():
                self.assertEqual(self.build(src, *opts), self.TEMPLATE
                                 + f'<script type="application/json" id="fpa-options">{options}</script>\n'
                                 + f'<script type="text/yaml" data-role="index" data-name="{src.name}">\n'
                                 + src.read_text(encoding="utf-8") + "</script>\n")

    @needs_script
    def test_yaml_is_embedded_unchanged_and_escaped(self):
        original = DEV.read_text(encoding="utf-8").replace("Gift cards", "Cartões </ScRiPt> <!-- cards")
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "hostile.fpa.yaml"
            src.write_text(original, encoding="utf-8")
            labels = Path(tmp) / "labels.json"
            labels.write_text('{"noData": "Não há </script>"}', encoding="utf-8")
            html = self.build(src, "--labels", str(labels))
        data = html[len(self.TEMPLATE):]
        self.assertIn('id="fpa-labels">{"noData": "Não há <\\/script>"}</script>', data)
        self.assertNotRegex(data, r"(?i)</script(?!>\n)")      # only the block terminators remain
        self.assertNotIn("<!--", data)
        block = data.split('data-role="index" data-name="hostile.fpa.yaml">\n', 1)[1].split("</script>\n", 1)[0]
        # undo the escaping exactly as the template does, and get the original file back
        restored = re.sub(r"<\\(/script)", r"<\1", block, flags=re.I).replace("<\\!--", "<!--")
        self.assertEqual(restored, original)

    @needs_script
    def test_split_detail_files_are_embedded(self):
        for flow in (False, None):   # block style and flow style ({ilf: ...}) for detail_files
            with tempfile.TemporaryDirectory() as tmp:
                index = yaml.safe_load(DEV.read_text(encoding="utf-8"))
                details = {}
                for t in ("ilf", "ei"):
                    items = index.pop(t)
                    items[0]["name"] = "Ação </script>"
                    details[f"shop.fpa.{t}.yaml"] = yaml.safe_dump({"type": t, t: items}, allow_unicode=True)
                index.update(split=True, detail_files={"ilf": "shop.fpa.ilf.yaml", "ei": "shop.fpa.ei.yaml"})
                index_text = "---\n" + yaml.safe_dump(index, sort_keys=False, default_flow_style=flow)
                for name, text in {"shop.fpa.yaml": index_text, **details}.items():
                    Path(tmp, name).write_text(text, encoding="utf-8")
                html = self.build(Path(tmp, "shop.fpa.yaml"))
            expected = (self.TEMPLATE + '<script type="application/json" id="fpa-options">{"lang":"en"}</script>\n'
                        + '<script type="text/yaml" data-role="index" data-name="shop.fpa.yaml">\n' + index_text + "</script>\n")
            for name, text in details.items():
                expected += (f'<script type="text/yaml" data-role="detail" data-name="{name}">\n'
                             + text.replace("</script", "<\\/script") + "</script>\n")
            self.assertEqual(html, expected)

    def test_powershell_script_is_ascii(self):
        # PowerShell 5.1 misreads other characters in a script without a byte-order mark
        self.assertTrue((ROOT / "assets" / "fpa.ps1").read_bytes().isascii())

    def test_template_scripts_cannot_end_early(self):
        # the template's own inline scripts must not contain sequences that end a script element
        for body in re.findall(r"<script>(.*?)</script>", self.TEMPLATE, re.S):
            self.assertNotRegex(body, r"(?i)</script|<!--|<script")

    def test_template_bundles_js_yaml(self):
        self.assertIn("js-yaml 4.1.0", self.TEMPLATE)
        self.assertTrue((ROOT / "assets" / "LICENSE-js-yaml").exists())

    def test_ifpug_tables_match_python(self):
        js = self.TEMPLATE
        for name, (row, rows, cols) in {m: (d["row"], d["rows"], d["cols"]) for m, d in fpa.MATRICES.items()}.items():
            m = re.search(name + r":\s*\{ row: '(\w+)', rows: (\[.*?\]\]), cols: (\[.*?\]\]) \}", js)
            self.assertIsNotNone(m, name)
            js_rows = ast.literal_eval(m.group(2).replace("INF", "1e999"))
            js_cols = ast.literal_eval(m.group(3).replace("INF", "1e999"))
            self.assertEqual(m.group(1), row)
            self.assertEqual([hi for _, hi in js_rows], rows, name)
            self.assertEqual([hi for _, hi in js_cols], cols, name)
        for t, (matrix, key, weights) in fpa.TYPE_INFO.items():
            m = re.search(t + r":\s*\{ m: '(\w+)',\s*key: '(\w+)', w: \{ Low: (\d+), Avg: (\d+), High: (\d+) \} \}", js)
            self.assertIsNotNone(m, t)
            self.assertEqual((m.group(1), m.group(2)), (matrix, key), t)
            self.assertEqual([int(x) for x in m.group(3, 4, 5)], [weights["Low"], weights["Avg"], weights["High"]], t)


if __name__ == "__main__":
    unittest.main()
