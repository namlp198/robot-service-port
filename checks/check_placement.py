"""Measure the placement rules of the brief (stage 3) on the board file.

Run with the Python that ships with KiCad. Exit code 1 when a limit is exceeded.
Distances are between pad edges, in millimetres. The limits are design targets of
this project, not datasheet limits; the datasheets only say "as close as possible".
"""
import math
import sys
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent.parent
board = pcbnew.LoadBoard(str(ROOT / "robot-service-port.kicad_pcb"))
parts = {f.GetReference(): f for f in board.GetFootprints()}
edge = board.GetBoardEdgesBoundingBox()
fails = 0

# (what, pin A, pin B, limit in mm)
NEAR = [
    ("CAN ESD to J1, CANH", "D4.1", "J1.3", 7.0),
    ("CAN ESD to J1, CANL", "D4.2", "J1.11", 5.0),
    ("CAN choke position to J1", "L1.3", "J1.11", 14.0),
    ("CAN choke position to transceiver", "U1.6", "L1.2", 3.0),
    ("CAN transceiver: 100 nF at VCC", "C1.1", "U1.3", 2.0),
    ("CAN transceiver: 100 nF at VIO", "C2.1", "U1.5", 2.0),
    ("CAN transceiver: 10 uF", "C3.1", "U1.3", 5.0),
    ("CAN transceiver: series resistor RXD", "R3.2", "U1.4", 2.0),
    ("CAN transceiver: pull-up on STB", "R2.2", "U1.8", 2.0),
    ("Termination: CANH side to ESD", "R6.1", "D4.1", 3.0),
    ("Termination: CANL side to ESD", "R7.1", "D4.2", 3.0),
    ("Signal ESD to J1, SWDIO", "D5.1", "J1.8", 5.0),
    ("Signal ESD to J1, SWCLK", "D5.2", "J1.16", 3.0),
    ("Signal ESD to J1, SWO", "D5.4", "J1.6", 6.0),
    ("Signal ESD to J1, NRST", "D5.5", "J1.14", 4.0),
    ("Signal ESD to J1, PLUG_DET", "D6.2", "J1.10", 3.0),
    ("Signal ESD to J1, VTREF", "D6.1", "J1.12", 6.0),
    ("PLUG_DET: series resistor behind the ESD array", "R15.2", "D6.2", 3.0),
    ("SWD: series resistor SWDIO to J4", "R8.1", "J4.2", 4.0),
    ("SWD: series resistor SWCLK to J4", "R9.1", "J4.4", 4.0),
    ("SWD: series resistor SWO to J4", "R10.1", "J4.6", 4.0),
    ("SWD: series resistor NRST to J4", "R11.1", "J4.10", 4.0),
    ("24 V: fuse to J2", "F1.1", "J2.1", 8.0),
    ("24 V: TVS to J1", "D1.2", "J1.1", 8.0),
    ("PLUG_DET: filter capacitor to J3", "C5.1", "J3.8", 10.0),
]
# 60 V nets: smallest gap between their pads and any other pad.
VIN_NETS, VIN_GAP = {"/VIN", "/VIN_24V"}, 0.6


def pads(name):
    ref, pin = name.split(".")
    return [p for p in parts[ref].Pads() if p.GetNumber() == pin]


def box_gap(p, q):
    r, s = p.GetBoundingBox(), q.GetBoundingBox()
    dx = max(r.GetLeft() - s.GetRight(), s.GetLeft() - r.GetRight(), 0)
    dy = max(r.GetTop() - s.GetBottom(), s.GetTop() - r.GetBottom(), 0)
    return math.hypot(dx, dy) / 1e6


def gap(a, b):
    """Smallest gap between the bounding boxes of two pads."""
    best = 1e9
    for p in pads(a):
        for q in pads(b):
            best = min(best, box_gap(p, q))
    return best


def report(ok, text):
    global fails
    fails += not ok
    print(f"[{'PASS' if ok else 'FAIL'}] {text}")


for what, a, b, limit in NEAR:
    value, nets = gap(a, b), {p.GetNetname() for p in pads(a) + pads(b)}
    report(value <= limit and len(nets) == 1, f"{what}: {a} to {b} {value:.1f} mm (limit {limit})"
           + (f", but the pins are on different nets: {sorted(nets)}" if len(nets) > 1 else ""))
hot = [p for f in parts.values() for p in f.Pads() if p.GetNetname() in VIN_NETS]
cold = [p for f in parts.values() for p in f.Pads() if p.GetNetname() not in VIN_NETS and p.IsOnLayer(pcbnew.F_Cu)
        and p.GetNumber()]
value, p, q = min(((box_gap(p, q), p, q) for p in hot for q in cold), key=lambda t: t[0])
report(value >= VIN_GAP, f"60 V pads to other pads: {value:.2f} mm (minimum {VIN_GAP}), "
       + " to ".join(f"{x.GetParentFootprint().GetReference()}.{x.GetNumber()}" for x in (p, q)))

bottom = [r for r, f in parts.items() if f.GetLayer() == pcbnew.B_Cu]
report(not bottom, f"one side assembly: {len(parts)} parts on top, {len(bottom)} on the bottom")
holes = sorted((round(f.GetPosition().x / 1e6 - 50, 2), round(f.GetPosition().y / 1e6 - 50, 2))
               for r, f in parts.items() if r.startswith("H"))
report(holes == [(3.5, 3.5), (3.5, 41.5), (56.5, 3.5), (56.5, 41.5)], f"mounting holes M3 at {holes}")
size = edge.GetWidth() / 1e6 - 0.1, edge.GetHeight() / 1e6 - 0.1
report(abs(size[0] - 60) < 0.01 and abs(size[1] - 45) < 0.01, f"board {size[0]:.1f} x {size[1]:.1f} mm (required 60 x 45)")
need = {"VIN", "+3V3", "VTREF", "GND", "SWDIO", "SWCLK", "SWO", "NRST", "CANH", "CANL", "PLUG_DET_J1"}
have = {p.GetNetname().split("/")[-1].removeprefix("T_") for r, f in parts.items() if r.startswith("TP") for p in f.Pads()}
report(need <= have, f"test points for {', '.join(sorted(need))}")
print("RESULT:", f"{fails} rules not met" if fails else "all placement rules met")
sys.exit(bool(fails))
