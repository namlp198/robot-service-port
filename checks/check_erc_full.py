"""Run ERC with every check on, also the four that KiCad ignores by default.

Works on a temporary copy, so the project settings stay as they are.
Exit code 1 when a violation is not in ACCEPTED.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from check_netlist import ROOT

KICAD = r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
OFF_BY_DEFAULT = ("single_global_label", "four_way_junction", "simulation_model_issue", "footprint_filter")
ACCEPTED = {
    ("footprint_filter", "J2"): "1x02 symbol on a 2x01 connector (one pin per row): pins 1 and 2 are the same",
}

with tempfile.TemporaryDirectory() as folder:
    copy = Path(folder)
    for path in list(ROOT.glob("*.kicad_sch")) + list(ROOT.glob("*.kicad_pro")) + list(ROOT.glob("*-lib-table")):
        shutil.copy(path, copy)
    shutil.copytree(ROOT / "lib", copy / "lib")
    project = copy / "robot-service-port.kicad_pro"
    data = json.loads(project.read_text(encoding="utf-8"))
    data.setdefault("erc", {}).setdefault("rule_severities", {}).update(dict.fromkeys(OFF_BY_DEFAULT, "warning"))
    project.write_text(json.dumps(data), encoding="utf-8")
    report = copy / "erc.json"
    subprocess.run([KICAD, "sch", "erc", "--severity-all", "--format", "json", "-o", str(report),
                    str(copy / "robot-service-port.kicad_sch")], check=True, capture_output=True)
    result = json.loads(report.read_text(encoding="utf-8"))

bad = 0
if result.get("ignored_checks"):
    bad += 1
    print("  [FAIL] still ignored:", result["ignored_checks"])
for sheet in result["sheets"]:
    for v in sheet["violations"]:
        ref = next((w for w in v["items"][0]["description"].split() if w[-1].isdigit()), "?")
        reason = ACCEPTED.get((v["type"], ref))
        bad += reason is None
        print(f"  [{'ACCEPTED' if reason else 'FAIL'}] {v['type']} {ref}: {reason or v['description']}")
print("RESULT:", f"{bad} violations not accepted" if bad else "no unexpected violation")
sys.exit(bool(bad))
