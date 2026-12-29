"""Compare J1 of this board with J1 of board A, pin by pin, using both netlists.

Usage: python checks/check_mating.py [board_a.kicad_sch]
Board A is expected in ../robot-service-probe. Exit code: 0 = the two boards fit,
1 = a pin does not fit, 2 = board A was not found.
"""
import sys
from pathlib import Path

from check_netlist import ROOT, export_netlist, short

# Pins where the two nets differ on purpose: pin -> (net on board A, net on board B)
SPECIAL = {"10": ("GND", "PLUG_DET_J1"), "5": ("T_VCP_RX", None), "13": ("T_VCP_TX", None)}


def j1(schematic):
    """Return {pin: net} of J1. None = not connected."""
    pins = {}
    for net in export_netlist(schematic).iter("net"):
        for node in net.findall("node"):
            if node.get("ref") == "J1":
                name = net.get("name")
                pins[node.get("pin")] = None if name.startswith("unconnected-") else short(name)
    return pins


def main():
    other = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        ROOT.parent / "robot-service-probe" / "robot-service-probe.kicad_sch"
    if not other.is_file():
        print(f"board A not found: {other}")
        sys.exit(2)
    a, b = j1(other), j1(ROOT / "robot-service-port.kicad_sch")
    bad = 0
    for pin in sorted(set(a) | set(b), key=int):
        got = (a.get(pin), b.get(pin))
        ok = got == SPECIAL[pin] if pin in SPECIAL else got[0] == got[1] is not None
        bad += not ok
        print(f"  [{'PASS' if ok else 'FAIL'}] pin {pin:>2}: board A {got[0] or 'open'}, board B {got[1] or 'open'}")
    ok = len(a) == len(b) == 16
    print("RESULT:", "J1 fits board A" if ok and not bad else f"{bad} pins do not fit, {len(a)}/{len(b)} pins read")
    sys.exit(bool(bad) or not ok)


if __name__ == "__main__":
    main()
