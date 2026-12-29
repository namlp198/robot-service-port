"""Prove that check_netlist.py finds wiring errors.

Copies the schematic to a temporary folder, breaks one thing per copy, and expects
the checker to fail and to name the broken pin. The project itself is not changed.
"""
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from check_netlist import ROOT


def swap(text, a, b, nth=0):
    """Swap the nth label of net a with the nth label of net b."""
    spots = []
    for name in (a, b):
        start = -1
        for _ in range(nth + 1):
            start = text.index(f'label "{name}"', start + 1)
        spots.append((start, name))
    (p1, n1), (p2, n2) = sorted(spots)
    end1, end2 = p1 + len(f'label "{n1}"'), p2 + len(f'label "{n2}"')
    return text[:p1] + f'label "{n2}"' + text[end1:p2] + f'label "{n1}"' + text[end2:]


def once(text, old, new):
    assert text.count(old) >= 1, old
    return text.replace(old, new, 1)


SHEET = "robot-service-port.kicad_sch"
CASES = {
    "no change": (None, None, None),
    # Labels are in drawing order: STM32 header, J1, CAN, ESD arrays, J4, series resistors, test points.
    "SWDIO and SWCLK swapped at J1": (SHEET, lambda t: swap(t, "T_SWDIO", "T_SWCLK"), "J1.8"),
    "SWDIO and SWCLK swapped at J4": (SHEET, lambda t: swap(t, "STM_SWDIO", "STM_SWCLK"), "J4.2"),
    "CANH and CANL swapped at J1": (SHEET, lambda t: swap(t, "CANH", "CANL"), "J1.3"),
    "FDCAN2 TX and RX swapped at J3": (SHEET, lambda t: swap(t, "FDCAN2_TX", "FDCAN2_RX"), "J3.3"),
    "fuse F1 bypassed": (SHEET, lambda t: once(t, 'label "VIN"', 'label "VIN_24V"'), "F1"),
    "wrong value": (SHEET, lambda t: once(t, '"60.4"', '"120"'), "R6"),
    "wrong part number": (SHEET, lambda t: once(t, '"MPN" "SMCJ60CA"', '"MPN" "SMCJ33CA"'), "D1"),
    "net renamed at one end": (SHEET, lambda t: once(t, 'label "CAN_STB"', 'label "CAN_XX"'), "CAN_XX"),
}


def run(case):
    name, (file, change, clue) = case
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder)
        for path in list(ROOT.glob("*.kicad_*")) + list(ROOT.glob("*-lib-table")):
            shutil.copy(path, copy)
        shutil.copytree(ROOT / "lib", copy / "lib")
        if file:
            path = copy / file
            before = path.read_text(encoding="utf-8")
            after = change(before)
            assert after != before, name
            path.write_text(after, encoding="utf-8", newline="\n")
        done = subprocess.run([sys.executable, "-X", "utf8", str(ROOT / "checks" / "check_netlist.py"),
                               str(copy / "robot-service-port.kicad_sch")],
                              capture_output=True, text=True, encoding="utf-8")
    hits = [line.strip() for line in done.stdout.splitlines() if "[FAIL]" in line]
    if clue is None:
        return name, done.returncode == 0 and not hits, "accepted"
    named = [h for h in hits if clue in h]
    return name, done.returncode == 1 and bool(named), named[0] if named else done.stdout + done.stderr


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        results = list(pool.map(run, CASES.items()))
    for name, ok, detail in results:
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    sys.exit(not all(ok for _, ok, _ in results))
