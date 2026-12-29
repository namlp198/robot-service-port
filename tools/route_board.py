"""Route board B: tracks, vias and copper areas. Run after tools/gen_board.py, with KiCad's Python:

  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/route_board.py

Differential pairs and copper areas are listed here by hand. tools/router.mjs (Node.js) routes the
rest. The result is written to robot-service-port.kicad_pcb; check it with checks/check_drc_full.py.
Coordinates are millimetres from the top left corner of the board, as in gen_board.py.
"""
import json
import math
import subprocess
import sys
import tempfile
from pathlib import Path

import pcbnew

from gen_board import BOARD, H, KICAD, OX, OY, PLACE, RADIUS, ROOT, VIN_NETS, W, at, mm

F, B, IN1, IN2 = pcbnew.F_Cu, pcbnew.B_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu
VIA = (0.5, 0.3)                          # signal via: diameter, drill
PVIA = (0.6, 0.3)                         # power via


def box(x1, y1, x2, y2):
    return [(x1, y1), (x2, y1), (x2, y2), (x1, y2)]


# (net, layer, outline, price for other nets that cross it). The fill keeps the net class clearance.
AREAS = [
    ("VIN", F, [(7.1, 32.1), (8.9, 32.1), (9.4, 34.5), (20.8, 34.5), (20.8, 37.2), (25.4, 37.2), (25.4, 34.0), (32.4, 34.0),
                (32.4, 38.9), (28.2, 38.9), (28.2, 42.1), (26.5, 42.1), (26.5, 39.5), (14.6, 39.5), (14.6, 38.0), (7.1, 38.0)], 50),
    ("VIN_24V", F, [(34.6, 34.0), (38.9, 34.0), (38.9, 35.4), (45.2, 35.4), (45.2, 38.2), (34.6, 38.2)], 50),
    ("SHELL", F, [(8.7, 40.6), (11.4, 40.6), (11.4, 42.4), (17.6, 42.4), (17.6, 44.2), (8.7, 44.2)], 50),
]
# Copper areas on In2: 3.3 V under J3 and U1, GND elsewhere. In1 is one GND area without cuts.
PLANES = [("+3V3", box(29.0, 12.3, 59.5, 32.6), 1)]
POWER_VIAS = {}
# GND vias next to these pads: (reference.pad, how many)
GND_VIAS = [("U1.2", 2), ("C1.2", 1), ("C2.2", 1), ("C3.2", 2), ("D1.1", 4), ("D4.3", 2), ("D5.3", 1), ("D5.8", 1), ("D6.3", 1),
            ("D6.8", 1), ("C6.2", 2), ("R16.2", 1), ("C4.2", 1), ("C5.2", 1), ("D2.1", 1), ("D3.2", 1)]
# CAN pair, made by hand: net: (layer, width, [polylines])
PAIRS = {
    "CANH": (F, 0.25, [
        [(8, 27), (9.5, 28.5), (12.3, 28.5), (13.75, 27.05), (23.63, 27.05), (23.93, 27.35), (23.93, 28.4), (24.43, 28.9), (25.41, 28.9)],
        [(18.2, 27.05), (18.2, 28.4)], [(21.3, 27.05), (21.3, 29)]]),
    "CANL": (F, 0.25, [
        [(11, 27), (12.85, 25.15), (23.63, 25.15), (23.93, 24.85), (23.93, 23.8), (24.43, 23.3), (25.41, 23.3)],
        [(18.2, 25.15), (18.2, 23.48)], [(21.3, 25.15), (21.3, 23.2)]]),
    "CANH_X": (F, 0.25, [[(28.47, 27.35), (29.6, 27.35), (30.215, 26.735), (30.93, 26.735)],
                         [(28.47, 27.35), (28.47, 28.4), (27.97, 28.9), (26.99, 28.9)]]),
    "CANL_X": (F, 0.25, [[(28.47, 24.85), (29.6, 24.85), (30.215, 25.465), (30.93, 25.465)],
                         [(28.47, 24.85), (28.47, 23.8), (27.97, 23.3), (26.99, 23.3)]]),
}
WIDTH = {n: 0.3 for n in VIN_NETS} | {n: 0.25 for n in ("CANH", "CANL", "CANH_X", "CANL_X", "SHELL")}
WIDE = {"VIN": 1.0, "VIN_24V": 1.0, "+3V3": 0.8, "GND": 0.5, "TERM_MID": 0.4, "VTREF": 0.3}
SWCLK, SWO, SWDIO, NRST = (("T_" + n, "STM_" + n) for n in ("SWCLK", "SWO", "SWDIO", "NRST"))
ORDER = {n: 2 for n in SWCLK + SWO + SWDIO} | {"GND": 9, "+3V3": 8}
# Clock and trace output stay apart, with GND between them.
APART = [(a, b, 0.6, 2.0) for a in SWCLK for b in SWO] + \
        [(a, b, 0.6, 0.6) for p, q in ((SWCLK, SWDIO), (SWO, SWDIO), (SWCLK, NRST), (SWO, NRST)) for a in p for b in q]
# PLUG_DET stays out of the CAN pair and the transceiver on F.Cu.
AVOID = {"nets": ("PLUG_DET",), "layer": 0, "cost": 200, "rects": [(17.0, 22.0, 37.6, 30.5)]}
FORCE = {}
HOLE_KEEPOUT = 3.7                        # radius without copper around the M3 holes, F.Cu and B.Cu: screw head and washer
HOLE_INNER = 2.6                          # the same on In1 and In2, 1 mm from the hole wall: the screw thread may cut into it
SOLID = ("D1", "D4", "C3", "C6")


def short(name):
    return name.split("/")[-1]


def nets_of(board):
    return {short(n): i for n, i in ((str(k), v) for k, v in board.GetNetsByName().items()) if n}


def job(board):
    pads, classes = [], {}
    hole_nets = 0
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            r = pad.GetBoundingBox()
            net = short(pad.GetNetname())
            hole = pad.GetDrillSize().x > 0
            if fp.GetReference().startswith("H"):
                r.Inflate(mm(HOLE_KEEPOUT) - r.GetWidth() // 2)
            if not net and not hole and pad.GetNumber() == "" and not pad.IsOnCopperLayer():
                continue                                             # paste only
            layers = [i for i, l in enumerate((F, B)) if pad.IsOnLayer(l)]
            if hole:
                layers = [0, 1]
            elif not layers:
                continue
            if not net:                                              # hole without a net, or a paste area of a pad
                same = [q for q in fp.Pads() if q.GetNetname() and q.GetBoundingBox().Contains(pad.GetPosition())]
                if same:
                    continue
                hole_nets += 1
            pads.append({"ref": fp.GetReference(), "number": pad.GetNumber(), "net": net or f"-{hole_nets}", "layers": layers,
                         "rect": [round(v / 1e6 - o, 4) for v, o in ((r.GetLeft(), OX), (r.GetTop(), OY), (r.GetRight(), OX), (r.GetBottom(), OY))],
                         "hole": hole, "joined": False,
                         # Tracks must end inside this part of the pad: round pads have no copper in the corners.
                         "shrink": round((0.15 if pad.GetShape() == pcbnew.PAD_SHAPE_CIRCLE else 0.1)
                                         * min(r.GetWidth(), r.GetHeight()) / 1e6, 3)})
            classes[net or f"-{hole_nets}"] = "VIN60" if net in VIN_NETS else "SHELL" if net == "SHELL" else \
                "Power" if net == "+3V3" else "Default" if net else "hole"
    pads.sort(key=lambda p: (p["net"], p["ref"], p["number"], p["rect"]))      # same input, same result
    clearance = {"Default": 0.15, "Power": 0.2, "VIN60": 0.6, "SHELL": 1.0, "hole": 0.25}
    nets = []
    planes = {n: [o] for n, o, _ in PLANES} | {"GND": [box(0.5, 0.5, W - 0.5, H - 0.5)]}
    holes = {n: [o for m, o, p in PLANES if m != n and p > next(q for k, _, q in PLANES if k == n)] for n, _, _ in PLANES}
    for net, cls in sorted(classes.items()):
        item = {"name": net, "clr": clearance[cls], "hw": WIDTH.get(net, 0.2) / 2, "wide": WIDE.get(net), "order": ORDER.get(net, 5), "prefer": 0,
                "segs": [], "vias": [{"x": x, "y": y, "r": PVIA[0] / 2, "hole": PVIA[1]} for x, y in POWER_VIAS.get(net, [])]}
        if net in planes:
            item["plane"], item["notPlane"] = planes[net], holes.get(net, [])
        if net in PAIRS:
            _, width, lines = PAIRS[net]
            item["segs"] = [{"l": 0, "x1": a[0], "y1": a[1], "x2": b[0], "y2": b[1], "hw": width / 2} for p in lines for a, b in zip(p, p[1:])]
        if net in FORCE:
            item["force"] = FORCE[net]
        nets.append(item)
    return {"width": W, "height": H, "radius": RADIUS, "via": {"r": VIA[0] / 2, "hole": VIA[1]}, "pads": pads, "nets": nets,
            "zones": [{"net": n, "layer": 0 if l == F else 1, "poly": o, "cost": c, "solid": True}
                      for n, l, o, c in AREAS],
            "pairs": [], "apart": APART, "avoid": AVOID, "seconds": 45,
            "stitch": {"net": "GND", "pads": GND_VIAS, "grid": 5.0}}


def add_zone(board, net, layer, outline, priority, name, solid=False, clearance=0.2):
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetNet(net)
    zone.SetZoneName(name)
    zone.SetAssignedPriority(priority)
    zone.SetLocalClearance(mm(clearance))
    zone.SetMinThickness(mm(0.2))
    zone.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL)
    zone.SetThermalReliefGap(mm(0.25))
    zone.SetThermalReliefSpokeWidth(mm(0.4))
    zone.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in outline:
        chain.Append(at(x, y))
    chain.SetClosed(True)
    zone.Outline().AddOutline(chain)
    board.Add(zone)


def no_pour(board, layer, x, y, half_x, half_y):
    """No copper area here on one outer layer: the pin has no room for two thermal spokes; the inner planes carry it."""
    zone = pcbnew.ZONE(board)
    zone.SetLayer(layer)
    zone.SetIsRuleArea(True)
    zone.SetDoNotAllowZoneFills(True)
    for allow in (zone.SetDoNotAllowTracks, zone.SetDoNotAllowVias, zone.SetDoNotAllowPads, zone.SetDoNotAllowFootprints):
        allow(False)
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for point in box(x - half_x, y - half_y, x + half_x, y + half_y):
        chain.Append(at(*point))
    chain.SetClosed(True)
    zone.Outline().AddOutline(chain)
    board.Add(zone)


def mounting_hole(board, x, y, on, radius, name):
    """No copper, track or via near a screw: the chassis must not touch GND or +3V3."""
    zone = pcbnew.ZONE(board)
    layers = pcbnew.LSET()
    for layer in on:
        layers.AddLayer(layer)
    zone.SetLayerSet(layers)
    zone.SetZoneName(name)
    zone.SetIsRuleArea(True)
    zone.SetDoNotAllowZoneFills(True)
    zone.SetDoNotAllowTracks(True)
    zone.SetDoNotAllowVias(True)
    zone.SetDoNotAllowPads(False)
    zone.SetDoNotAllowFootprints(False)
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for k in range(48):
        angle = math.tau * k / 48
        chain.Append(at(x + radius * math.cos(angle), y + radius * math.sin(angle)))
    chain.SetClosed(True)
    zone.Outline().AddOutline(chain)
    board.Add(zone)


def fix_thermals(board):
    """Find pads without room for two thermal spokes and give them a good connection. Returns how many.

    A small SMD pad joins the copper area directly (it also has its own via). A plated hole loses the
    connection on that one layer and keeps the other planes, so it can still be soldered by hand.
    """
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "drc.json"
        subprocess.run([str(KICAD / "bin/kicad-cli.exe"), "pcb", "drc", "--severity-all", "--format", "json", "-o", str(out), str(BOARD)],
                       check=True, capture_output=True)
        found = [v for v in json.loads(out.read_text(encoding="utf-8"))["violations"] if v["type"] == "starved_thermal"]
    pads = {p.m_Uuid.AsString(): p for f in board.GetFootprints() for p in f.Pads()}
    zones = {z.m_Uuid.AsString(): z for z in board.Zones()}
    for v in found:
        pad = next(pads[i["uuid"]] for i in v["items"] if i["uuid"] in pads)
        zone = next(zones[i["uuid"]] for i in v["items"] if i["uuid"] in zones)
        if pad.GetDrillSize().x:
            r = pad.GetBoundingBox()
            no_pour(board, zone.GetLayer(), pad.GetPosition().x / 1e6 - OX, pad.GetPosition().y / 1e6 - OY,
                    r.GetWidth() / 2e6 + 0.3, r.GetHeight() / 2e6 + 0.3)
        else:
            pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        print(f"thermal: {pad.GetParentFootprint().GetReference()}.{pad.GetNumber()} on {board.GetLayerName(zone.GetLayer())}")
    return len(found)


def main():
    board = pcbnew.LoadBoard(str(BOARD))
    if len(board.GetTracks()) or len(board.Zones()):
        sys.exit("the board already has tracks; run gen_board.py --discard-tracks first")
    nets = nets_of(board)
    data = job(board)
    with tempfile.TemporaryDirectory() as folder:
        a, b = Path(folder) / "in.json", Path(folder) / "out.json"
        a.write_text(json.dumps(data), encoding="utf-8")
        if "--job" in sys.argv:
            Path(sys.argv[-1]).write_text(json.dumps(data), encoding="utf-8")
            return
        code = subprocess.run(["node", str(ROOT / "tools/router.mjs"), str(a), str(b)]).returncode
        routes = json.loads(b.read_text(encoding="utf-8"))["routes"]
    for item in data["nets"]:
        if item["segs"] or item["vias"]:
            routes.setdefault(item["name"], {"segs": [], "vias": []})
            routes[item["name"]]["segs"] += item["segs"]
            routes[item["name"]]["vias"] += item["vias"]
    for name, route in routes.items():
        if name not in nets:
            continue
        for s in route["segs"]:
            track = pcbnew.PCB_TRACK(board)
            track.SetStart(at(s["x1"], s["y1"]))
            track.SetEnd(at(s["x2"], s["y2"]))
            track.SetWidth(mm(round(2 * s["hw"], 3)))
            track.SetLayer((F, B)[s["l"]])
            track.SetNet(nets[name])
            board.Add(track)
        for v in route["vias"]:
            via = pcbnew.PCB_VIA(board)
            via.SetPosition(at(v["x"], v["y"]))
            via.SetWidth(mm(2 * v["r"]))
            via.SetDrill(mm(v["hole"]))
            via.SetNet(nets[name])
            board.Add(via)
    for i, (net, layer, outline, _) in enumerate(AREAS):
        add_zone(board, nets[net], layer, outline, 10 + i, f"{net} area", solid=True)
    for net, outline, priority in PLANES:
        add_zone(board, nets[net], IN2, outline, priority, f"{net} plane")
    for layer, name in ((F, "GND top"), (IN1, "GND plane"), (IN2, "GND inner 2"), (B, "GND bottom")):
        add_zone(board, nets["GND"], layer, box(0.3, 0.3, W - 0.3, H - 0.3), 0, name)
    for ref, (x, y, _) in PLACE.items():
        if ref.startswith("H"):
            mounting_hole(board, x, y, (F, B), HOLE_KEEPOUT, "M3 screw head")
            mounting_hole(board, x, y, (IN1, IN2), HOLE_INNER, "M3 screw thread")
    for ref in SOLID:
        for pad in board.FindFootprintByReference(ref).Pads():
            pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    for _ in range(4):
        pcbnew.ZONE_FILLER(board).Fill(board.Zones())
        pcbnew.SaveBoard(str(BOARD), board, True)
        if not fix_thermals(board):
            break
    print(f"board routed: {len(board.GetTracks())} tracks and vias, {len(board.Zones())} copper areas")
    sys.exit(code)


if __name__ == "__main__":
    main()
