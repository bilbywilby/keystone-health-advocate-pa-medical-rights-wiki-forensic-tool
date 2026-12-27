import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts/check_frontend_checklist_gate.py"


class FrontendChecklistGateTests(unittest.TestCase):
    def test_gate_file_is_valid_and_release_blockers_are_clear(self) -> None:
        gate = ROOT / "docs" / "frontend_checklist_gate.json"
        obj = json.loads(gate.read_text(encoding="utf-8"))
        self.assertEqual(obj["schema_version"], "1.0.0")
        self.assertTrue(obj["rules"])
        r = subprocess.run(
            [sys.executable, str(SCRIPT), "--gate", str(gate), "--waivers", str(ROOT / "config/waivers.json")],
            capture_output=True, text=True, check=False,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        out = json.loads(r.stdout)
        self.assertTrue(out["ok"])
        self.assertEqual(out["errors"], [])

    def test_expired_waiver_is_fail_closed(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            gate = Path(td) / "gate.json"
            waivers = Path(td) / "waivers.json"
            gate.write_text(json.dumps({"rules":[{"id":"x.y","priority":"high","status":"waived","evidence":["x"]}]}), encoding="utf-8")
            waivers.write_text(json.dumps({"waivers":[{"rule_id":"x.y","owner":"t","reason":"r","expires_at":"2000-01-01"}]}), encoding="utf-8")
            r = subprocess.run([sys.executable, str(SCRIPT), "--gate", str(gate), "--waivers", str(waivers)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            obj = json.loads(r.stdout)
            self.assertFalse(obj["ok"])
            self.assertTrue(any("active non-expired waiver" in e for e in obj["errors"]))

    def test_active_waiver_allows_waived_status(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            gate = Path(td) / "gate.json"
            waivers = Path(td) / "waivers.json"
            gate.write_text(json.dumps({"rules":[{"id":"x.y","priority":"high","status":"waived","evidence":["x"]}]}), encoding="utf-8")
            waivers.write_text(json.dumps({"waivers":[{"rule_id":"x.y","owner":"t","reason":"r","expires_at":"2099-01-01"}]}), encoding="utf-8")
            r = subprocess.run([sys.executable, str(SCRIPT), "--gate", str(gate), "--waivers", str(waivers)], capture_output=True, text=True)
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            obj = json.loads(r.stdout)
            self.assertTrue(obj["ok"])


if __name__ == "__main__":
    unittest.main()
