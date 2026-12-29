"""Write lib/service_port.kicad_sym and the project footprints.

The symbols and footprints that board A already has are copied from its library, so
both boards use the same checked data. New here: the FTSH-105 footprint, and J2 with
its silk screen cut at the board edge.
"""
from pathlib import Path

from ksch import Str, child, children, dump, parse

ROOT = Path(__file__).resolve().parent.parent
LIB = ROOT / "lib"
BOARD_A = ROOT.parent / "robot-service-probe" / "lib"
FOOTPRINTS = Path(r"C:\Program Files\KiCad\10.0\share\kicad\footprints")
NAME = "service_port"
SYMBOLS = ("TCAN3413", "ESD2CANFD24", "CMC_ACT45B", "ServicePort_J1")
COPIED = ("CMC_TDK_ACT45B", "MicroFit_43045-1600_BoardEdge")
J1_FP, CMC_FP = COPIED[1], COPIED[0]
J2_FP = "MicroFit_43045-0200_BoardEdge"
J4_FP = "PinHeader_2x05_P1.27mm_Samtec_FTSH-105"


def build():
    if not BOARD_A.is_dir():
        if (LIB / f"{NAME}.kicad_sym").is_file():
            print("board A not found next to this repository: the library stays as it is")
            return
        raise SystemExit(f"{BOARD_A} not found")
    source = parse((BOARD_A / "service_probe.kicad_sym").read_text(encoding="utf-8"))
    parts = [s for s in children(source, "symbol") if str(s[1]) in SYMBOLS]
    if len(parts) != len(SYMBOLS):
        raise SystemExit("a symbol is missing in the library of board A")
    for part in parts:
        for prop in children(part, "property"):
            prop[2] = Str(str(prop[2]).replace("service_probe:", f"{NAME}:"))
    tree = ["kicad_symbol_lib", ["version", "20251024"], ["generator", Str("kicad_symbol_editor")],
            ["generator_version", Str("10.0")]] + parts
    write(LIB / f"{NAME}.kicad_sym", tree)
    pretty = LIB / f"{NAME}.pretty"
    pretty.mkdir(parents=True, exist_ok=True)
    for name in COPIED:
        text = (BOARD_A / "service_probe.pretty" / f"{name}.kicad_mod").read_text(encoding="utf-8")
        (pretty / f"{name}.kicad_mod").write_text(text, encoding="utf-8", newline="\n")
    samtec_ftsh(pretty)
    trim_silk(pretty, "Connector_Molex", "Molex_Micro-Fit_3.0_43045-0200_2x01_P3.00mm_Horizontal", J2_FP, -7.7)


def samtec_ftsh(pretty):
    """KiCad 2x05 1.27 mm header with the pads of the Samtec FTSH-1XX-XX-XXX-DV-XXX drawing, revision H.

    Pads 2.79 x 0.74 mm, 6.86 mm outside. KiCad has 2.4 mm pads, 6.3 mm outside. Pin order is the same.
    """
    source = "PinHeader_2x05_P1.27mm_Vertical_SMD"
    tree = parse((FOOTPRINTS / "Connector_PinHeader_1.27mm.pretty" / f"{source}.kicad_mod").read_text(encoding="utf-8"))
    pads = children(tree, "pad")
    if len(pads) != 10:
        raise SystemExit(f"{source}: expected 10 pads, found {len(pads)}")
    for pad in pads:
        at, size = child(pad, "at"), child(pad, "size")
        at[1] = "2.035" if float(at[1]) > 0 else "-2.035"
        size[1:3] = ["2.79", "0.74"]
    child(tree, "descr")[1] = Str(f"KiCad footprint {source} with the pads of Samtec drawing FTSH-1XX-XX-XXX-DV-XXX rev H")
    tree[1] = Str(J4_FP)
    write(pretty / f"{J4_FP}.kicad_mod", tree)


def trim_silk(pretty, lib, source, name, limit):
    """Copy a KiCad footprint and cut the silk screen that would lie beyond the board edge.

    The connector body overhangs the edge. Pads, holes, courtyard and Fab layer are unchanged.
    """
    tree = parse((FOOTPRINTS / f"{lib}.pretty" / f"{source}.kicad_mod").read_text(encoding="utf-8"))
    out = []
    for item in tree:
        if isinstance(item, list) and item[0] == "fp_line" and "F.SilkS" in item_layer(item):
            start, end = (next(k for k in item if isinstance(k, list) and k[0] == n) for n in ("start", "end"))
            (x1, y1), (x2, y2) = ((float(k[1]), float(k[2])) for k in (start, end))
            if y1 < limit and y2 < limit:
                continue
            if min(y1, y2) < limit:
                x = x1 + (x2 - x1) * (limit - y1) / (y2 - y1)
                cut = start if y1 < limit else end
                cut[1:3] = [f"{x:g}", f"{limit:g}"]
        if isinstance(item, list) and item[0] == "descr":
            item[1] = Str(f"KiCad footprint {source}, silk screen cut at the board edge")
        out.append(item)
    out[1] = Str(name)
    write(pretty / f"{name}.kicad_mod", out)


def item_layer(item):
    return next((k[1] for k in item if isinstance(k, list) and k[0] == "layer"), "")


def write(path, tree):
    path.write_text(dump(tree) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    build()
    print("library written")
