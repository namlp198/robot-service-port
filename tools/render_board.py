"""Render the board to outputs/board-*.png.

Run with the Python that ships with KiCad. The installed 3D library has no model for some
parts (connectors, module, buttons, fuse, choke). On a temporary copy they get a plain box:
length and width from the Fab layer, height as listed here. The board file is not changed.
"""
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pcbnew

ROOT = Path(__file__).resolve().parent.parent
KICAD = Path(r"C:\Program Files\KiCad\10.0\bin\kicad-cli.exe")
# footprint name part: (height mm, colour, extra round button height, box limits x1 y1 x2 y2 in the footprint)
BOXES = {
    "MicroFit_43045-1600": (9.0, "0.10 0.10 0.10", 0, (-3.58, -8.92, 24.58, 0.99)),
    "MicroFit_43045-0200": (9.0, "0.10 0.10 0.10", 0, (-3.58, -8.92, 3.58, 0.99)),
    "JST_XA_B08B": (7.0, "0.92 0.90 0.84", 0, (-2.45, -2.35, 19.95, 3.4)),
    "Fuseholder_Littelfuse": (3.8, "0.15 0.15 0.15", 0, (-4.9, -2.5, 4.9, 2.5)),
}
VIEWS = {"top": ["--side", "top"], "bottom": ["--side", "bottom"],
         "3d": ["--perspective", "--rotate", "-45,0,25"]}


def box(limits, z1, z2, colour):
    """VRML box. KiCad reads one VRML unit as 2.54 mm, with y pointing up."""
    x1, y1, x2, y2 = limits
    centre = ((x1 + x2) / 2, -(y1 + y2) / 2, (z1 + z2) / 2)
    size = (x2 - x1, y2 - y1, z2 - z1)
    c, s = (" ".join(f"{v / 2.54:.5f}" for v in t) for t in (centre, size))
    return (f"Transform {{ translation {c} children [ Shape {{ appearance Appearance {{ material Material "
            f"{{ diffuseColor {colour} }} }} geometry Box {{ size {s} }} }} ] }}\n")


def main():
    with tempfile.TemporaryDirectory() as folder:
        copy = Path(folder) / "board.kicad_pcb"
        shutil.copy(ROOT / "robot-service-port.kicad_pcb", copy)
        board = pcbnew.LoadBoard(str(copy))
        for fp in board.GetFootprints():
            for key, (height, colour, button, limits) in BOXES.items():
                if key in fp.GetFPIDAsString():
                    text = "#VRML V2.0 utf8\n" + box(limits, 0, height, colour)
                    if button:
                        text += box((-1, -1, 1, 1), height, height + button, "0.1 0.1 0.1")
                    path = Path(folder) / f"{key}.wrl"
                    path.write_text(text, encoding="utf-8")
                    model = pcbnew.FP_3DMODEL()
                    model.m_Filename = str(path)
                    fp.Models().clear()
                    fp.Models().push_back(model)
        pcbnew.SaveBoard(str(copy), board, True)

        def view(item):
            out = ROOT / "outputs" / f"board-{item[0]}.png"
            return subprocess.run([str(KICAD), "pcb", "render", "--quality", "basic", "-w", "1800", "--height", "1100",
                                   "--zoom", "1.05" if item[0] in ("top", "bottom") else "0.95", "--background",
                                   "opaque", *item[1], "-o", str(out), str(copy)], capture_output=True).returncode

        with ThreadPoolExecutor(3) as pool:
            codes = list(pool.map(view, VIEWS.items()))
    print("rendered:", dict(zip(VIEWS, codes)))
    sys.exit(any(codes))


if __name__ == "__main__":
    main()
