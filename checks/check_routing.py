"""Measure the routing rules of the brief (stage 4) on the board file. Run with KiCad's Python.

Signal rules are measured here. checks/power_paths.mjs (Node.js) computes the resistance of the
power paths from the real copper. Exit code 1 when a rule is not met.
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent.parent
board = pcbnew.LoadBoard(str(ROOT / "robot-service-port.kicad_pcb"))
fails = 0
LAYERS = [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu]


def report(ok, text):
    global fails
    fails += not ok
    print(f"[{'PASS' if ok else 'FAIL'}] {text}")


def short(name):
    return name.split("/")[-1]


tracks = [t for t in board.GetTracks() if t.GetClass() == "PCB_TRACK"]
vias = [t for t in board.GetTracks() if t.GetClass() == "PCB_VIA"]
seg = {}
for t in tracks:
    s, e = t.GetStart(), t.GetEnd()
    seg.setdefault(short(t.GetNetname()), []).append((t.GetLayer(), s.x / 1e6, s.y / 1e6, e.x / 1e6, e.y / 1e6, t.GetWidth() / 1e6))


def length(net):
    return sum(math.hypot(x2 - x1, y2 - y1) for _, x1, y1, x2, y2, _ in seg.get(net, []))


def distance(px, py, s):
    _, x1, y1, x2, y2, w = s
    dx, dy = x2 - x1, y2 - y1
    k = dx * dx + dy * dy
    t = min(1, max(0, ((px - x1) * dx + (py - y1) * dy) / k)) if k else 0
    return math.hypot(px - x1 - t * dx, py - y1 - t * dy) - w / 2


# 1. GND plane on In1
plane = [z for z in board.Zones() if z.IsOnLayer(pcbnew.In1_Cu) and not z.GetIsRuleArea()]
fill = pcbnew.SHAPE_POLY_SET(plane[0].GetFilledPolysList(pcbnew.In1_Cu)) if len(plane) == 1 else None
if fill:
    fill.Unfracture()                     # KiCad stores holes as slits; turn them back into holes
report(fill is not None and short(plane[0].GetNetname()) == "GND" and fill.OutlineCount() == 1
       and not any(t.GetLayer() == pcbnew.In1_Cu for t in tracks),
       f"In1 is one GND area in one piece, without tracks; {fill.Area() / 1e12:.0f} mm2 of 2700")
# Longest cut: antipads that touch each other form one hole in the plane.
hole = max((max(c.BBox().GetWidth(), c.BBox().GetHeight()) / 1e6 for c in (fill.CHole(0, i) for i in range(fill.HoleCount(0)))), default=0)
report(hole <= 8, f"longest opening in the In1 plane {hole:.1f} mm (limit 8)")

# 2. SWCLK and SWO
def close_length(a, b, gap):
    total = 0
    for s in (x for n in a for x in seg.get(n, [])):
        n = max(1, int(math.hypot(s[3] - s[1], s[4] - s[2]) / 0.1))
        for k in range(n):
            x, y = s[1] + (s[3] - s[1]) * (k + 0.5) / n, s[2] + (s[4] - s[2]) * (k + 0.5) / n
            if any(o[0] == s[0] and distance(x, y, o) - s[5] / 2 < gap for m in b for o in seg.get(m, [])):
                total += math.hypot(s[3] - s[1], s[4] - s[2]) / n
    return total


clk, swo, dio = (("T_" + n, "STM_" + n) for n in ("SWCLK", "SWO", "SWDIO"))
near = close_length(clk, swo, 0.5)
report(near <= 6, f"SWCLK runs {near:.1f} mm closer than 0.5 mm to SWO (limit 6: pins of D5 and J4); 0.5 mm leaves room for GND copper")
gap = min((distance(s[k], s[k + 1], o) - s[5] / 2 for n in clk for s in seg.get(n, []) for k in (1, 3)
           for m in swo for o in seg.get(m, []) if o[0] == s[0]), default=99)
print(f"       smallest gap SWCLK to SWO on one layer: {gap:.2f} mm")
print("       " + ", ".join(f"{n} {sum(map(length, nets)):.0f} mm" for n, nets in (("SWCLK", clk), ("SWO", swo), ("SWDIO", dio))))

# 3. CAN pair: on F.Cu only. Branches to the test points and the termination count as stubs.
for net in ("CANH", "CANL", "CANH_X", "CANL_X"):
    report(all(s[0] == pcbnew.F_Cu for s in seg[net]), f"{net}: {length(net):.1f} mm, F.Cu only")
trunk = [sum(math.hypot(s[3] - s[1], s[4] - s[2]) for s in seg[n] if min(s[1], s[3]) < 23.6 + 50 and abs(s[3] - s[1]) > 0.01) for n in ("CANH", "CANL")]
report(abs(trunk[0] - trunk[1]) <= 5, f"CANH / CANL, J1 to L1: {trunk[0]:.1f} / {trunk[1]:.1f} mm, difference {abs(trunk[0] - trunk[1]):.1f} mm (limit 5)")
print(f"       {len(vias)} vias, {sum(short(v.GetNetname()) == 'GND' for v in vias)} of them GND")

# 4. mounting holes: free of copper under the screw head and washer (M3 washer: 3.5 mm radius)
for ref in ("H1", "H2", "H3", "H4"):
    c = board.FindFootprintByReference(ref).GetPosition()
    disc = pcbnew.SHAPE_POLY_SET()
    disc.NewOutline()
    for k in range(72):
        disc.Append(int(c.x + 3.5e6 * math.cos(math.tau * k / 72)), int(c.y + 3.5e6 * math.sin(math.tau * k / 72)))
    area = 0
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        for zone in board.Zones():
            if zone.IsOnLayer(layer) and not zone.GetIsRuleArea():
                part = pcbnew.SHAPE_POLY_SET(zone.GetFilledPolysList(layer))
                part.BooleanIntersection(disc)
                area += part.Area() / 1e12
    touch = [t for t in tracks + vias if min(math.hypot(p.x - c.x, p.y - c.y) for p in (t.GetStart(), t.GetEnd())) / 1e6 < 3.5 + 0.25]
    report(area < 1e-6 and not touch, f"{ref}: {area:.2f} mm2 copper area and {len(touch)} tracks or vias within 3.5 mm on the outer layers (limit 0)")

# inner copper near the hole wall: the screw thread may cut into it
INNER = 2.50
for ref in ("H1", "H2", "H3", "H4"):
    c = board.FindFootprintByReference(ref).GetPosition()
    near = []
    for layer in (pcbnew.In1_Cu, pcbnew.In2_Cu):
        filled = [z.GetFilledPolysList(layer) for z in board.Zones() if z.IsOnLayer(layer) and not z.GetIsRuleArea()]
        shapes = filled + [i.GetEffectiveShape(layer) for i in tracks + vias + [p for p in board.GetPads() if p.GetNumber()] if i.IsOnLayer(layer)]
        near += [s for s in shapes if s.Collide(pcbnew.VECTOR2I(c.x, c.y), int(INNER * 1e6))]
    report(not near, f"{ref}: {len(near)} copper items within {INNER} mm on the inner layers (limit 0)")

# 5. power paths
def polygons(net, layer):
    out = []
    for zone in board.Zones():
        if zone.IsOnLayer(layer) and not zone.GetIsRuleArea() and short(zone.GetNetname()) == net:
            polys = pcbnew.SHAPE_POLY_SET(zone.GetFilledPolysList(layer))
            for i in range(polys.OutlineCount()):
                rings = [polys.Outline(i)] + [polys.CHole(i, h) for h in range(polys.HoleCount(i))]
                out.append([[[r.CPoint(k).x / 1e6, r.CPoint(k).y / 1e6] for k in range(r.PointCount())] for r in rings])
    return out


# (net, from pad, to pad, current in A, allowed resistance in milliohm)
PATHS = [("VIN_24V", "J2.1", "F1.1", 1.0, 10), ("VIN", "F1.2", "J1.1", 1.0, 10), ("GND", "J1.9", "J2.2", 1.0, 10),
         ("+3V3", "J3.1", "U1.3", 0.2, 60), ("GND", "U1.2", "J3.2", 0.2, 20)]
jobs = []
for net, a, b, amps, limit in PATHS:
    item = {"net": net, "a": a, "b": b, "amps": amps, "limit": limit, "layers": [], "vias": [], "pads": []}
    for layer in LAYERS:
        item["layers"].append({"polys": polygons(net, layer), "segs": [s[1:] for s in seg.get(net, []) if s[0] == layer]})
    item["vias"] = [[v.GetPosition().x / 1e6, v.GetPosition().y / 1e6, 0.3] for v in vias if short(v.GetNetname()) == net]
    for fp in board.GetFootprints():
        for p in fp.Pads():
            if short(p.GetNetname()) == net:
                r = p.GetBoundingBox()
                item["pads"].append({"name": f"{fp.GetReference()}.{p.GetNumber()}", "rect": [r.GetLeft() / 1e6, r.GetTop() / 1e6, r.GetRight() / 1e6, r.GetBottom() / 1e6],
                                     "layers": [i for i, l in enumerate(LAYERS) if p.IsOnLayer(l)], "hole": p.GetDrillSize().x > 0})
    jobs.append(item)
with tempfile.TemporaryDirectory() as folder:
    path = Path(folder) / "paths.json"
    path.write_text(json.dumps(jobs), encoding="utf-8")
    fails += subprocess.run(["node", str(ROOT / "checks/power_paths.mjs"), str(path)]).returncode
print("RESULT:", f"{fails} rules not met" if fails else "all routing rules met")
sys.exit(bool(fails))
