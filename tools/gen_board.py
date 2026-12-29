"""Place the parts of board B and write robot-service-port.kicad_pcb.

Run with the Python that ships with KiCad:
  "C:\\Program Files\\KiCad\\10.0\\bin\\python.exe" tools/gen_board.py
It builds the board from the schematic netlist and the PLACE table. It stops when
the board already has tracks, so routing work is not lost, or when KiCad has it open.
--discard-tracks overrides the first check; run tools/route_board.py afterwards.
All coordinates are millimetres from the top left corner of the board.
"""
import json
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent.parent
NAME = "robot-service-port"
BOARD = ROOT / f"{NAME}.kicad_pcb"
KICAD = Path(r"C:\Program Files\KiCad\10.0")
W, H, RADIUS = 60.0, 45.0, 2.5
OX, OY = 50.0, 50.0                      # board corner on the drawing sheet

# ref: (x, y, rotation)
PLACE = {
    # connectors, holes
    "J1": (8, 33, 90), "J2": (44, 37, 180), "J3": (56, 31.25, 90), "J4": (37, 8.3, 180), "J5": (10, 42, 0),
    "H1": (3.5, 3.5, 0), "H2": (3.5, 41.5, 0), "H3": (56.5, 3.5, 0), "H4": (56.5, 41.5, 0),
    # shell RC
    "R16": (13.8, 41.9, 90), "C6": (16.6, 41.9, 90),
    # 24 V input, from J2 to J1
    "F1": (33.5, 35.9, 180), "TP1": (26.5, 36.6, 0), "D1": (20, 35.9, 180),
    "R1": (28.8, 41.2, 0), "D2": (33.6, 41, 180), "D3": (33.6, 43.3, 0),
    # CAN, from J1 to the right
    "D4": (14.7, 26.1, 180), "R6": (18.2, 29.9, 270), "R7": (18.2, 22, 90), "C4": (18.2, 18.9, 0),
    "TP10": (21.3, 29, 0), "TP11": (21.3, 23.2, 0),
    "L1": (26.2, 26.1, 180), "R4": (26.2, 28.9, 180), "R5": (26.2, 23.3, 180),
    "U1": (33.4, 26.1, 180), "C1": (38.4, 25.46, 0), "C2": (32.1, 22.7, 0), "C3": (39.3, 22.2, 0),
    "R3": (38.4, 24.2, 180), "R2": (31.9, 29.8, 180),
    # ESD arrays at J1
    "D5": (13.6, 14.4, 0), "D6": (13.7, 30.2, 0),
    # SWD, from J4 to the left
    "R11": (30.2, 5.76, 180), "R10": (30.2, 8.3, 180), "R9": (30.2, 9.57, 180), "R8": (30.2, 10.84, 180),
    "R12": (30.2, 4.3, 0), "R13": (36.5, 13.2, 180),
    "TP5": (18.5, 10, 0), "TP6": (24, 10, 0), "TP7": (18.5, 15, 0), "TP8": (24, 15, 0), "TP9": (29.5, 15, 0),
    # plug detect
    "R15": (15.85, 30.2, 90), "TP12": (26.3, 31.3, 0), "R14": (46, 13.1, 0), "C5": (46, 14.4, 180),
    # supply test points
    "TP2": (45.6, 29.5, 0), "TP3": (41.3, 29.5, 0), "TP4": (35, 16.5, 0),
}

# Names of the test points, printed on the board: ref: (name, dx, dy)
TP_NAMES = {"TP1": ("VIN", 0, -1.9), "TP2": ("+3V3", 0, -1.9), "TP3": ("GND", 0, -1.9), "TP4": ("GND", 0, 1.9),
            "TP5": ("SWDIO", 0, 1.9), "TP6": ("SWCLK", 0, 1.9), "TP7": ("SWO", 0, 1.9), "TP8": ("NRST", 0, 1.9),
            "TP9": ("VTREF", 0, 1.9), "TP10": ("CANH", 0, 1.9), "TP11": ("CANL", 0, -1.9), "TP12": ("PLUG", 2.9, 0.2)}
# Top side texts: (text, x, y, size, rotation). The bottom faces the robot, so everything needed is on top.
TOP_TEXT = [
    ("DISABLE MOTOR POWER BEFORE DEBUG", 30, 1.2, 1.0, 0),
    ("24 V FROM CONVERTER ONLY, NOT BATTERY", 30, 2.9, 1.0, 0),
    ("J1", 5.4, 37.9, 1.0, 0), ("SHELL", 10.4, 39.5, 0.8, 0),
    ("J2 24 V IN", 44, 32.05, 0.8, 0), ("+", 49, 37, 1.5, 0), ("GND", 41.4, 34, 0.8, 0),
    ("1 A SLOW 125 V", 33.5, 32.45, 0.8, 0), ("24 V OK", 34, 39.25, 0.8, 0),
    ("J3 STM32", 49.4, 9.5, 0.8, 0), ("J4 SWD\nNUCLEO CN5", 46.4, 5.8, 0.8, 0),
] + [(name, 50.3, 31.25 - 2.5 * i, 0.8, 0) for i, name in
     enumerate(("3V3", "GND", "TX", "GND", "RX", "GND", "STB", "PLUG"))]
BOTTOM_TEXT = [
    ("ROBOT SERVICE PORT  REV 0.2", 32, 8, 1.2, 0),
    ("NOT A SAFETY DEVICE", 32, 12, 1.0, 0),
    ("24 V FROM CONVERTER ONLY\nNEVER FROM THE BATTERY", 32, 17, 1.2, 0),
    ("DO NOT CONNECT TO THE MOTOR CAN BUS", 33, 22, 1.0, 0),
]
# Pin 1 marks: triangle tip (x, y), direction it points to, position of the "1"
PIN1 = [((8, 37.1), (0, -1), (9.6, 37.7)), ((40.9, 10.84), (-1, 0), (42.7, 10.84)), ((52, 32.6), (1, 0), (50.3, 32.6))]

VIN_NETS = ["VIN", "VIN_24V"]            # 60 V nets keep 0.6 mm (IPC-2221, uncoated, 51-100 V)
STACKUP = [("F.Mask", 0.01524, None), ("F.Cu", 0.035, None), ("dielectric 1", 0.2104, ("prepreg", 4.4)),
           ("In1.Cu", 0.0152, None), ("dielectric 2", 1.065, ("core", 4.6)), ("In2.Cu", 0.0152, None),
           ("dielectric 3", 0.2104, ("prepreg", 4.4)), ("B.Cu", 0.035, None), ("B.Mask", 0.01524, None)]


def mm(value):
    return pcbnew.FromMM(float(value))


def at(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def netlist():
    with tempfile.TemporaryDirectory() as folder:
        out = Path(folder) / "n.xml"
        subprocess.run([str(KICAD / "bin/kicad-cli.exe"), "sch", "export", "netlist", "--format", "kicadxml",
                        "-o", str(out), str(ROOT / f"{NAME}.kicad_sch")], check=True, capture_output=True)
        return ET.parse(out).getroot()


def load_footprint(name):
    lib, item = name.split(":")
    own = ROOT / "lib" / f"{lib}.pretty"
    folder = own if own.is_dir() else KICAD / "share/kicad/footprints" / f"{lib}.pretty"
    footprint = pcbnew.FootprintLoad(str(folder), item)
    if footprint is None:
        sys.exit(f"footprint not found: {name}")
    footprint.SetFPIDAsString(name)
    return footprint


def add_text(board, text, x, y, size, rot, layer):
    for i, line in enumerate(text.split("\n")):
        item = pcbnew.PCB_TEXT(board)
        item.SetText(line)
        item.SetLayer(layer)
        item.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
        item.SetTextThickness(mm(max(0.12, size * 0.15)))
        item.SetTextAngleDegrees(rot)
        item.SetMirrored(layer == pcbnew.B_SilkS)
        item.SetPosition(at(x, y + (i - (text.count("\n")) / 2) * size * 1.5))
        board.Add(item)


def add_line(board, start, end, layer, width):
    line = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_SEGMENT)
    line.SetStart(at(*start))
    line.SetEnd(at(*end))
    line.SetLayer(layer)
    line.SetWidth(mm(width))
    board.Add(line)


def outline(board):
    r = RADIUS
    for a, b in (((r, 0), (W - r, 0)), ((W, r), (W, H - r)), ((W - r, H), (r, H)), ((0, H - r), (0, r))):
        add_line(board, a, b, pcbnew.Edge_Cuts, 0.1)
    k = r * (1 - 2 ** -0.5)
    for a, m, b in (((0, r), (k, k), (r, 0)), ((W - r, 0), (W - k, k), (W, r)),
                    ((W, H - r), (W - k, H - k), (W - r, H)), ((r, H), (k, H - k), (0, H - r))):
        arc = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_ARC)
        arc.SetArcGeometry(at(*a), at(*m), at(*b))
        arc.SetLayer(pcbnew.Edge_Cuts)
        arc.SetWidth(mm(0.1))
        board.Add(arc)


def silk(board):
    for args in TOP_TEXT:
        add_text(board, *args, pcbnew.F_SilkS)
    for args in BOTTOM_TEXT:
        add_text(board, *args, pcbnew.B_SilkS)
    for ref, (name, dx, dy) in TP_NAMES.items():
        add_text(board, name, PLACE[ref][0] + dx, PLACE[ref][1] + dy, 0.8, 0, pcbnew.F_SilkS)
    for (x, y), (dx, dy), number in PIN1:
        mark = pcbnew.PCB_SHAPE(board, pcbnew.SHAPE_T_POLY)
        points = [(x, y), (x - 0.6 * abs(dy) - 1.1 * dx, y - 0.6 * abs(dx) - 1.1 * dy),
                  (x + 0.6 * abs(dy) - 1.1 * dx, y + 0.6 * abs(dx) - 1.1 * dy)]
        mark.SetPolyPoints(pcbnew.VECTOR_VECTOR2I([at(*p) for p in points]))
        mark.SetFilled(True)
        mark.SetLayer(pcbnew.F_SilkS)
        mark.SetWidth(mm(0.1))
        board.Add(mark)
        add_text(board, "1", *number, 1.0, 0, pcbnew.F_SilkS)


def references(board):
    """Print the reference of every part next to it, where it covers no pad, hole or other text."""
    boxes = lambda r, m=0.0: (r.GetLeft() / 1e6 - m, r.GetTop() / 1e6 - m, r.GetRight() / 1e6 + m, r.GetBottom() / 1e6 + m)
    taken, done = [], []
    for item in board.GetDrawings():
        if item.GetLayer() == pcbnew.F_SilkS:
            taken.append(boxes(item.GetBoundingBox(), 0.1))
    for fp in board.GetFootprints():
        taken += [boxes(p.GetBoundingBox(), 0.2) for p in fp.Pads()]
        taken += [boxes(g.GetBoundingBox(), 0.1) for g in fp.GraphicalItems() if g.GetLayer() == pcbnew.F_SilkS]
        taken.append(boxes(fp.GetCourtyard(pcbnew.F_CrtYd).BBox(), -0.15))
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        ref = fp.GetReference()
        if ref[0] in "HTJ":                                          # named by the texts above
            continue
        x1, y1, x2, y2 = boxes(fp.GetCourtyard(pcbnew.F_CrtYd).BBox())
        cx, cy, half = (x1 + x2) / 2, (y1 + y2) / 2, 0.38 * len(ref)
        spots = [(cx + dx, y, 0) for dy in (0.5, 0.8) for dx in (0, -0.6, 0.6, -1.2, 1.2) for y in (y1 - dy, y2 + dy)]
        spots += [(x, cy + dy, 0) for d in (0.1, 0.5) for dy in (0, -0.5, 0.5, -1, 1) for x in (x1 - half - d, x2 + half + d)]
        spots += [(x, cy + dy, 90) for d in (0.5, 0.8) for dy in (0, -0.6, 0.6) for x in (x1 - d, x2 + d)]
        for x, y, rot in spots:
            w, h = (half, 0.42) if rot == 0 else (0.42, half)
            box = (x - w, y - h, x + w, y + h)
            inside = OX + 0.5 < box[0] and box[2] < OX + W - 0.5 and OY + 0.5 < box[1] and box[3] < OY + H - 0.5
            if inside and not any(box[0] < t[2] and t[0] < box[2] and box[1] < t[3] and t[1] < box[3] for t in taken):
                add_text(board, ref, x - OX, y - OY, 0.8, rot, pcbnew.F_SilkS)
                taken.append(box)
                done.append(ref)
                break
        else:
            print(f"no room for the name of {ref}")
    print(f"names printed: {len(done)}")


def place(board, root):
    refs = {c.get("ref") for c in root.iter("comp")}
    if refs != set(PLACE):
        sys.exit(f"not placed: {sorted(refs - set(PLACE))}; not in schematic: {sorted(set(PLACE) - refs)}")
    pins = {}
    for net in root.iter("net"):
        name = net.get("name")
        if name.startswith("unconnected-"):          # KiCad stores a slash of a pin name escaped
            name = name.replace("/", "{slash}")
        item = pcbnew.NETINFO_ITEM(board, name)
        board.Add(item)
        for node in net.iter("node"):
            pins[node.get("ref"), node.get("pin")] = item
    for comp in root.iter("comp"):
        ref = comp.get("ref")
        x, y, rot = PLACE[ref]
        fp = load_footprint(comp.findtext("footprint"))
        fp.SetReference(ref)
        fp.SetValue(comp.findtext("value"))
        for field in comp.iter("field"):
            if field.get("name") not in ("Footprint", "Reference", "Value"):
                fp.SetField(field.get("name"), field.text or "")
        sheet = comp.find("sheetpath")
        fp.SetPath(pcbnew.KIID_PATH(sheet.get("tstamps") + comp.findtext("tstamps")))
        fp.SetSheetname(sheet.get("names"))
        props = {p.get("name"): p.get("value") for p in comp.findall("property")}
        fp.SetSheetfile(props.get("Sheetfile", ""))
        fp.SetExcludedFromBOM("exclude_from_bom" in props)
        fp.SetDNP("dnp" in props)
        board.Add(fp)
        fp.SetPosition(at(x, y))
        fp.SetOrientationDegrees(rot)
        for pad in fp.Pads():
            if (ref, pad.GetNumber()) in pins:
                pad.SetNet(pins[ref, pad.GetNumber()])
        for field in fp.GetFields():
            if not field.IsReference():
                field.SetVisible(False)
        text = fp.Reference()
        text.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        text.SetTextThickness(mm(0.12))
        # Assembly drawing: every reference on the Fab layer. references() prints them on the silk screen.
        text.SetLayer(pcbnew.F_Fab)
        text.SetPosition(fp.GetPosition())
        for item in list(fp.GraphicalItems()):
            if isinstance(item, pcbnew.PCB_TEXT) and item.GetText() == "${REFERENCE}":
                fp.Remove(item)


def project_settings():
    """Net classes and the limits of the PCB house. No DRC severity is changed."""
    path = ROOT / f"{NAME}.kicad_pro"
    data = json.loads(path.read_text(encoding="utf-8"))
    base = {"bus_width": 12, "clearance": 0.15, "diff_pair_gap": 0.2, "diff_pair_via_gap": 0.25,
            "diff_pair_width": 0.2, "line_style": 0, "microvia_diameter": 0.3, "microvia_drill": 0.1,
            "name": "Default", "pcb_color": "rgba(0, 0, 0, 0.000)", "priority": 2147483647,
            "schematic_color": "rgba(0, 0, 0, 0.000)", "track_width": 0.2, "via_diameter": 0.5,
            "via_drill": 0.3, "wire_width": 6}
    extra = [("VIN60", 0.6, 1.0), ("Power", 0.2, 0.8), ("SHELL", 1.0, 1.0)]
    classes = [base] + [dict(base, name=n, clearance=c, track_width=t, priority=i)
                        for i, (n, c, t) in enumerate(extra)]
    patterns = [("*" + n, "VIN60") for n in VIN_NETS]
    patterns += [("*" + n, "Power") for n in ("+3V3",)] + [("*SHELL", "SHELL")]
    data["net_settings"] = {"classes": classes, "meta": {"version": 5}, "net_colors": None,
                            "netclass_assignments": None,
                            "netclass_patterns": [{"netclass": c, "pattern": p} for p, c in patterns]}
    design = data.setdefault("board", {}).setdefault("design_settings", {})
    design["rules"] = {"min_clearance": 0.127, "min_track_width": 0.127, "min_via_diameter": 0.4,
                       "min_via_annular_width": 0.1, "min_through_hole_diameter": 0.2,
                       "min_hole_to_hole": 0.25, "min_hole_clearance": 0.2, "min_copper_edge_clearance": 0.3,
                       "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.12}
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8", newline="\n")


def stackup_text():
    """JLCPCB JLC04161H-7628, 1.6 mm; values from https://jlcpcb.com/impedance."""
    rows = []
    for name, thickness, dielectric in STACKUP:
        kind, er = dielectric or ("copper" if name.endswith("Cu") else
                                  ("Top" if name[0] == "F" else "Bottom") + " Solder Mask", None)
        rows.append(f'\t\t\t(layer "{name}" (type "{kind}") (thickness {thickness})'
                    + (f' (material "FR4") (epsilon_r {er}) (loss_tangent 0.02)' if er else "") + ")")
    return "\t\t(stackup\n" + "\n".join(rows) + '\n\t\t\t(copper_finish "ENIG")\n\t\t\t(dielectric_constraints no)\n\t\t)\n'


def main():
    if list(ROOT.glob("~*.lck")):
        sys.exit("KiCad has this project open; close it first")
    if "--discard-tracks" not in sys.argv and BOARD.exists() and "(segment" in BOARD.read_text(encoding="utf-8"):
        sys.exit("the board has tracks; edit it in KiCad or with the routing script instead")
    board = pcbnew.CreateEmptyBoard()
    board.SetCopperLayerCount(4)
    board.GetDesignSettings().SetBoardThickness(mm(1.6))
    title = board.GetTitleBlock()
    title.SetTitle("Robot service port - board B")
    title.SetRevision("0.2")
    title.SetDate("2026-12-29")
    place(board, netlist())
    outline(board)
    silk(board)
    references(board)
    pcbnew.SaveBoard(str(BOARD), board, True)
    text = BOARD.read_text(encoding="utf-8")
    text = text.replace("\t(setup\n", "\t(setup\n" + stackup_text(), 1)
    for name, use in (("In1.Cu", "GND"), ("In2.Cu", "PWR")):
        text = text.replace(f'"{name}" signal', f'"{name}" power "{use}"', 1)
    BOARD.write_text(text, encoding="utf-8", newline="\n")
    project_settings()
    print(f"board written: {len(PLACE)} parts")


if __name__ == "__main__":
    main()
