"""Draw the schematic of board B (robot-service-port), one A3 sheet.

It overwrites the .kicad_sch file, so edits made in KiCad are lost: use it only while
the script is the source of the drawing. It stops when KiCad has a file open.
It never reads checks/expected_nets.yaml; that file is the independent reference.
"""
import json
import sys
from pathlib import Path

import gen_library
from ksch import Library, Sheet, Str, dump, uid

ROOT = Path(__file__).resolve().parent.parent
PROJECT = "robot-service-port"
REV, DATE = "0.3", "2026-12-29"
LIB = gen_library.NAME

R0402 = "Resistor_SMD:R_0402_1005Metric"
R0603 = "Resistor_SMD:R_0603_1608Metric"
R1206 = "Resistor_SMD:R_1206_3216Metric"
C0402 = "Capacitor_SMD:C_0402_1005Metric"
C0805 = "Capacitor_SMD:C_0805_2012Metric"
C1206 = "Capacitor_SMD:C_1206_3216Metric"

# (value, footprint): (manufacturer, MPN, LCSC, dielectric). Same parts as board A where possible.
# Stock from jlcsearch.tscircuit.com, 2026-12-29. All resistors are 1 %.
_UR = "UNI-ROYAL"
GENERIC = {
    ("33", R0402): (_UR, "0402WGF330JTCE", "C25105"), ("100", R0402): (_UR, "0402WGF1000TCE", "C25076"),
    ("1k", R0402): (_UR, "0402WGF1001TCE", "C11702"), ("10k", R0402): (_UR, "0402WGF1002TCE", "C25744"),
    ("0", R0603): (_UR, "0603WAF0000T5E", "C21189"), ("22k", R1206): (_UR, "1206W4F2202T5E", "C25830"),
    ("60.4", R1206): (_UR, "1206W4F604JT5E", "C57572"), ("1M", R1206): (_UR, "1206W4F1004T5E", "C17927"),
    ("4.7n", C0402): ("Yageo", "CC0402KRX7R9BB472", "C106208", "X7R"),
    ("100n", C0402): ("Samsung", "CL05B104KB54PNC", "C307331", "X7R"),
    ("10u", C0805): ("Samsung", "CL21A106KAYNNNE", "C15850", "X5R"),
    ("4.7n", C1206): ("Yageo", "CC1206KKX7RCBB472", "C107198", "X7R"),
}


def mpn(maker, number, lcsc="", datasheet=None):
    fields = {"Manufacturer": maker, "MPN": number, "LCSC": lcsc}
    if datasheet:
        fields["Datasheet"] = datasheet
    return fields


def generic(value, fp):
    maker, number, lcsc, *kind = GENERIC[value, fp]
    return {**mpn(maker, number, lcsc), **({"Dielectric": kind[0]} if kind else {"Tolerance": "1 %"})}


class Board(Sheet):
    heading = "Robot service port"
    comment = "Board B. Fixed in the robot. 24 V from the converter, never from the battery."

    def r(self, ref, value, x, y, rot=0, fp=R0402, **kw):
        return self.part("Device:R", ref, value, x, y, rot, fp=fp, fields=generic(value, fp), **kw)

    def c(self, ref, value, x, y, rot=0, fp=C0402, rating=None, **kw):
        return self.part("Device:C", ref, value, x, y, rot, fp=fp, rating=rating, fields=generic(value, fp), **kw)

    def cap_to_gnd(self, ref, value, x, rail, fp=C0402, rating=None):
        self.c(ref, value, x, rail + 3.5, fp=fp, rating=rating)
        self.wire((x, rail), (x, rail + 2))
        self.gnd((x, rail + 5))

    def tp(self, ref, name, x, y, rot=0):
        side = {0: {"Reference": (0.6, -1.4, "left"), "Value": (0.6, -0.6, "left")},
                180: {"Reference": (0.6, 0.9, "left"), "Value": (0.6, 1.7, "left")},
                270: {"Reference": (1.6, 0, "left"), "Value": None}}[rot]
        self.part("Connector:TestPoint", ref, name, x, y, rot, texts=side,
                  fp="TestPoint:TestPoint_Pad_D1.5mm", in_bom=False)


def input_block(s):
    s.frame(5, 6, 62, 33, "24 V INPUT, FUSE, CLAMP, LED")
    s.part("Connector_Generic:Conn_01x02", "J2", "43045-0200", 10, 16, 0, "y",
           fp=f"{LIB}:{gen_library.J2_FP}",
           fields=mpn("Molex", "43045-0200", "C122431", "https://www.es.co.th/Schemetic/PDF/430450200.PDF"),
           texts={"Reference": (-2, -2.2, "left"), "Value": (-2, -1.4, "left")})
    s.text("1: +24 V\n2: GND", (6.5, 18.5))
    s.wire((12, 16), (19.5, 16))
    s.label("VIN_24V", (13, 16))
    s.wire((12, 17), (13, 17), (13, 24))
    s.gnd((13, 24))
    s.wire((13, 23), (18, 23))
    s.power("PWR_FLAG", (18, 23))
    s.part("Device:Fuse", "F1", "0154001.DRT", 21, 16, 90, fp="Fuse:Fuseholder_Littelfuse_Nano2_154x",
           rating="1 A slow, 125 V DC, replaceable",
           fields=mpn("Littelfuse", "0154001.DRT", "C206909", "https://www.lcsc.com/datasheet/C206909.pdf"),
           texts={"Reference": (0, -1.0, None), "Value": (0, 1.1, None), "Rating": (0, 1.9, None)})
    s.wire((22.5, 16), (56, 16))
    s.label("VIN", (24, 16))
    s.wire((34, 16), (34, 19.5))
    s.part("Device:D_TVS", "D1", "SMCJ60CA", 34, 21, 90, fp="Diode_SMD:D_SMC",
           fields=mpn("BORN", "SMCJ60CA", "C511910",
                      "https://datasheet.lcsc.com/datasheet/pdf/2fbf12c65b5205f8a570dec2e320393c.pdf?productCode=C511910"),
           rating="VRWM 60 V", texts={"Reference": (-1.0, -0.8, "right"), "Value": (-1.0, 0, "right"),
                                      "Rating": (-1.0, 0.8, "right")})
    s.gnd((34, 22.5))
    s.wire((43, 16), (43, 18))
    s.r("R1", "22k", 43, 19.5, fp=R1206)
    s.wire((43, 21), (43, 24))
    s.label("LED_VIN_A", (44, 22.5))
    s.wire((43, 22.5), (51, 22.5), (51, 24))
    s.part("Device:LED", "D2", "GREEN", 43, 25.5, 90, fp="LED_SMD:LED_0603_1608Metric",
           fields=mpn("Hubei KENTO", "KT-0603G", "C12624", "https://www.lcsc.com/datasheet/C12624.pdf"),
           texts={"Reference": (-1.4, -0.4, "right"), "Value": (-1.4, 0.4, "right")})
    s.part("Diode:1N4148W", "D3", "1N4148W", 51, 25.5, 270, fp="Diode_SMD:D_SOD-123",
           fields=mpn("Semtech Electronics", "1N4148W", "C81598", "https://www.lcsc.com/datasheet/C81598.pdf"),
           texts={"Reference": (1.2, -0.4, "left"), "Value": (1.2, 0.4, "left")})
    s.gnd((43, 27), (51, 27))
    s.tp("TP1", "VIN", 56, 16)
    s.text("LED on = 24 V present and F1 good. D3 protects only the LED when J2 is wired backwards.\n"
           "REVERSED J2 IS NOT PROTECTED HERE: fit a fuse at the converter and check polarity first.", (6.5, 30.5))


def stm32_block(s):
    s.frame(64, 6, 112, 33, "J3: TO THE STM32")
    s.part("Connector_Generic:Conn_01x08", "J3", "B08B-XASK-1-A", 69, 19, 0, "y",
           fp="Connector_JST:JST_XA_B08B-XASK-1-A_1x08_P2.50mm_Vertical",
           fields=mpn("JST", "B08B-XASK-1-A", "C491710", "https://www.lcsc.com/datasheet/C491710.pdf"),
           texts={"Reference": (-2.5, -5.2, "left"), "Value": (-2.5, -4.4, "left")})
    s.wire((71, 16), (74, 16), (74, 13))
    s.power("+3V3", (74, 13))
    s.wire((74, 15), (78, 15))
    s.power("PWR_FLAG", (78, 15))
    for y in (17, 19, 21):
        s.wire((71, y), (72, y))
    s.wire((72, 17), (72, 26))
    s.gnd((72, 26))
    for net, y in (("FDCAN2_TX", 18), ("FDCAN2_RX", 20), ("CAN_STB", 22)):
        s.wire((71, y), (79, y))
        s.label(net, (74, y))
    s.wire((71, 23), (96.5, 23))
    s.label("PLUG_DET", (74, 23))
    s.power("+3V3", (86, 17))
    s.wire((86, 17), (86, 18))
    s.r("R14", "10k", 86, 19.5)
    s.wire((86, 21), (86, 23))
    s.wire((92, 23), (92, 24))
    s.c("C5", "100n", 92, 25.5)
    s.gnd((92, 27))
    s.r("R15", "1k", 98, 23, 90)
    s.wire((99.5, 23), (110, 23))
    s.label("PLUG_DET_J1", (101, 23))
    s.text("PLUG_DET is low when the probe is plugged in.", (76, 30.5))


def port_block(s):
    s.frame(114, 6, 160, 50, "J1: SERVICE PORT (HARNESS TO PT02E-14-19S)")
    s.part(f"{LIB}:ServicePort_J1", "J1", "43045-1600", 142, 22, fp=f"{LIB}:{gen_library.J1_FP}",
           fields=mpn("Molex", "43045-1600", "C277731"))
    for net, y in (("VIN", 15), ("CANH", 17), ("CANL", 18), ("T_SWDIO", 21), ("T_SWCLK", 22), ("T_SWO", 23),
                   ("T_NRST", 24), ("VTREF", 25), ("PLUG_DET_J1", 26)):
        s.wire((135, y), (127, y))
        s.label(net, (127.5, y))
    s.nc((135, 19), (135, 20))
    s.wire((135, 27), (133, 27), (133, 33))
    for y in range(28, 32):
        s.wire((135, y), (133, y))
    s.gnd((133, 33))
    s.text("UART (4, 5) stays open:\nPD8 and PD9 belong to the\nLoRa receiver.", (115, 19))
    s.text("Same pins and PT letters as board A,\ndocs/j1-harness.md there.", (137, 35))
    s.part("Connector_Generic:Conn_01x01", "J5", "SHELL", 120, 42, 180,
           fp="Connector_Wire:SolderWire-0.5sqmm_1x01_D0.9mm_OD2.1mm", in_bom=False,
           texts={"Reference": (-0.5, -2.0, "left"), "Value": (-0.5, -1.2, "left")})
    s.wire((122, 42), (142, 42))
    s.label("SHELL", (124, 42))
    for x in (132, 142):
        s.wire((x, 42), (x, 42.5))
        s.gnd((x, 45.5))
    s.r("R16", "1M", 132, 44, fp=R1206)
    s.c("C6", "4.7n", 142, 44, fp=C1206, rating="1 kV")
    s.text("J5: wire from the metal shell of the PT receptacle", (115, 48))


def can_block(s):
    s.dx, s.dy = -35, 29
    s.frame(40, 6, 111, 52, "CAN FD TRANSCEIVER, FIXED TERMINATION, ESD")
    s.part(f"{LIB}:TCAN3413", "U1", "TCAN3413DR", 59, 34, fp="Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
           fields=mpn("Texas Instruments", "TCAN3413DR", "C22433320"),
           texts={"Reference": (1.6, -5.2, "left"), "Value": (1.6, -4.5, "left")})
    s.gnd((59, 39))
    s.wire((54, 31), (50, 31), (50, 27), (49, 27))
    s.label("CAN_RXD", (50.5, 31))
    s.r("R3", "33", 47.5, 27, 90)
    s.wire((46, 27), (41, 27))
    s.label("FDCAN2_RX", (41.5, 27))
    s.wire((54, 32), (47, 32))
    s.label("FDCAN2_TX", (47.5, 32))
    s.wire((54, 36), (41, 36))
    s.label("CAN_STB", (47.5, 36))
    s.power("+3V3", (43, 31))
    s.wire((43, 31), (43, 32))
    s.r("R2", "10k", 43, 33.5)
    s.wire((43, 35), (43, 36))
    s.wire((58, 29), (58, 18), (77, 18))
    s.wire((60, 29), (60, 18))
    s.power("+3V3", (58, 18))
    s.cap_to_gnd("C1", "100n", 67, 18)
    s.cap_to_gnd("C2", "100n", 72, 18)
    s.cap_to_gnd("C3", "10u", 77, 18, fp=C0805, rating="25 V")
    s.wire((64, 33), (72.5, 33))
    s.label("CANH_X", (65, 33))
    s.wire((64, 35), (72.5, 35))
    s.label("CANL_X", (65, 35))
    s.part(f"{LIB}:CMC_ACT45B", "L1", "ACT45B-510-2P", 75, 34, fp=f"{LIB}:{gen_library.CMC_FP}", dnp=True,
           fields=mpn("TDK", "ACT45B-510-2P-TL003", "C76584"),
           texts={"Reference": (4, 0.2, "left"), "Value": None})
    s.wire((70, 33), (70, 29), (73.5, 29))
    s.r("R4", "0", 75, 29, 90, fp=R0603)
    s.wire((76.5, 29), (80, 29), (80, 33))
    s.wire((70, 35), (70, 39), (73.5, 39))
    s.r("R5", "0", 75, 39, 90, fp=R0603)
    s.wire((76.5, 39), (80, 39), (80, 35))
    s.wire((77.5, 33), (109, 33))
    s.label("CANH", (105.5, 33))
    s.wire((77.5, 35), (109, 35))
    s.label("CANL", (105.5, 35))
    s.tp("TP10", "CANH", 90, 33)
    s.tp("TP11", "CANL", 91, 35, 180)
    s.wire((84, 33), (84, 38))
    s.r("R6", "60.4", 84, 39.5, fp=R1206)
    s.wire((84, 41), (84, 43), (95, 43), (95, 41))
    s.r("R7", "60.4", 95, 39.5, fp=R1206)
    s.wire((95, 38), (95, 35))
    s.label("TERM_MID", (85, 43))
    s.wire((90, 43), (90, 44))
    s.c("C4", "4.7n", 90, 45.5, rating="50 V")
    s.gnd((90, 47))
    s.wire((101, 33), (101, 40.5))
    s.wire((103, 35), (103, 40.5))
    s.part(f"{LIB}:ESD2CANFD24", "D4", "ESD2CANFD24DBZR", 102, 43, fp="Package_TO_SOT_SMD:SOT-23",
           fields=mpn("Texas Instruments", "ESD2CANFD24DBZR", "C20345391"),
           texts={"Reference": (2.3, -0.4, "left"), "Value": (-3.5, 4.8, "left")})
    s.gnd((102, 45.5))
    s.text("R2 keeps the transceiver in standby while the STM32 is in reset.\n"
           "L1 not fitted. To use it, remove R4 and R5.\n"
           "Do not connect this bus to the motor CAN bus.", (41, 47.5))
    s.dx = s.dy = 0


def esd_block(s):
    s.frame(78, 35, 112, 81, "ESD ARRAYS, NEXT TO J1")
    for ref, y, left, right in (("D5", 46, ("T_SWDIO", "T_SWCLK"), ("T_SWO", "T_NRST")),
                                ("D6", 62, ("VTREF", "PLUG_DET_J1"), None)):
        s.part("Power_Protection:TPD4E05U06DQA", ref, "TPD4E05U06DQAR", 95, y,
               fp="Package_SON:USON-10_2.5x1.0mm_P0.5mm",
               fields=mpn("Texas Instruments", "TPD4E05U06DQAR", "C138714"),
               texts={"Reference": (-3, -5.0, "left"), "Value": (-3, -4.2, "left")})
        for net, ny in zip(left, (y - 1, y + 1)):
            s.wire((90, ny), (82, ny))
            s.label(net, (82.5, ny))
        if right:
            for net, ny in zip(right, (y - 1, y + 1)):
                s.wire((100, ny), (107, ny))
                s.label(net, (101.5, ny))
        else:
            s.nc((100, y - 1), (100, y + 1))
        s.nc((90, y - 3), (90, y + 3), (100, y - 3), (100, y + 3))
        s.gnd((95, y + 5))
    s.text("D6: two spare channels.\nCANH and CANL: D4. VIN: D1.", (79.5, 74))


def swd_block(s):
    s.frame(5, 83, 76, 112, "J4: SWD, 10-PIN CABLE TO CN5 OF THE NUCLEO")
    s.part("Connector:Conn_ARM_JTAG_SWD_10", "J4", "FTSH-105-01-L-DV-K", 16, 100,
           fp=f"{LIB}:{gen_library.J4_FP}",
           fields=mpn("Samtec", "FTSH-105-01-L-DV-K", "C5155080",
                      "https://suddendocs.samtec.com/catalog_english/ftsh_smt.pdf"),
           texts={"Reference": (-10, -9, "left"), "Value": (-10, -8.2, "left")})
    s.wire((16, 94), (16, 90), (23, 90))
    s.label("STM_VTREF", (17, 90))
    s.power("PWR_FLAG", (23, 90))
    for net, y in (("STM_NRST", 97), ("STM_SWCLK", 99), ("STM_SWDIO", 100), ("STM_SWO", 101)):
        s.wire((21, y), (28, y))
        s.label(net, (22, y))
    s.nc((21, 102))
    s.gnd((16, 106))
    s.wire((15, 106), (16, 106))
    for ref, value, a, b, y in (("R8", "33", "STM_SWDIO", "T_SWDIO", 88), ("R9", "33", "STM_SWCLK", "T_SWCLK", 91.5),
                                ("R10", "33", "STM_SWO", "T_SWO", 95), ("R11", "100", "STM_NRST", "T_NRST", 98.5),
                                ("R13", "1k", "STM_VTREF", "VTREF", 106)):
        s.wire((36, y), (52.5, y))
        s.label(a, (36.5, y))
        s.r(ref, value, 54, y, 90)
        s.wire((55.5, y), (65, y))
        s.label(b, (58, y))
    s.wire((45, 98.5), (45, 101))
    s.r("R12", "10k", 45, 102.5)
    s.wire((45, 104), (45, 106))
    s.text("MIPI10 pin n = STDC14 pin n + 2. R13 limits a short at the port to 3.3 mA.\n"
           "R12 hardens NRST against leakage at the port.", (27, 108.5))


def test_block(s):
    s.frame(78, 83, 112, 112, "TEST POINTS, MOUNTING HOLES M3")
    for i, (ref, net) in enumerate((("TP5", "T_SWDIO"), ("TP6", "T_SWCLK"), ("TP7", "T_SWO"),
                                    ("TP8", "T_NRST"), ("TP9", "VTREF"), ("TP12", "PLUG_DET_J1"))):
        x, y = 80 + 16 * (i // 3), 88 + 2.5 * (i % 3)
        s.wire((x, y), (x + 7, y))
        s.label(net, (x + 0.5, y))
        s.tp(ref, net, x + 7, y, 270)
    s.power("+3V3", (81, 99))
    s.wire((81, 99), (81, 100), (84, 100))
    s.tp("TP2", "+3V3", 84, 100, 270)
    for ref, x in (("TP3", 93), ("TP4", 102)):
        s.wire((x, 100), (x - 2, 100), (x - 2, 101))
        s.gnd((x - 2, 101))
        s.tp(ref, "GND", x, 100, 270)
    for i in range(4):
        s.part("Mechanical:MountingHole", f"H{i + 1}", "M3", 82 + 8 * i, 107.5, in_bom=False,
               fp="MountingHole:MountingHole_3.2mm_M3", texts={"Reference": (1.1, 0, "left"), "Value": None})
    s.text("Holes are not plated: no connection to GND.", (79.5, 109.8))


def notes(s):
    s.frame(114, 52, 160, 91, "NOTES")
    s.text("DISABLE MOTOR POWER BEFORE DEBUG\n24 V FROM THE CONVERTER ONLY,\nNEVER FROM THE BATTERY",
           (115.5, 55.5), 2, True)
    s.text("This port is not a safety function and does not replace the E-stop.\n"
           "The 24 V line must stay on when motor power is off.", (115.5, 64))
    s.text("J3 to NUCLEO-H755ZI-Q", (115.5, 69), 1.5, True)
    rows = (("1", "+3V3", "", "CN11-16"), ("2", "GND", "", "CN11-20"), ("3", "FDCAN2_TX", "PB6", "CN12-17"),
            ("4", "GND", "", "CN12-20"), ("5", "FDCAN2_RX", "PB12", "CN12-16"), ("6", "GND", "", "CN12-9"),
            ("7", "CAN_STB", "PC7", "CN12-19"), ("8", "PLUG_DET", "PB15", "CN12-26"))
    for i, row in enumerate(rows):
        for text, x in zip(row, (115.5, 118, 126, 132)):
            if text:
                s.text(text, (x, 71 + i))
    s.text("CN11-18, next to the 3V3 pin, is 5 V. CN11 and CN12 are not fitted: solder headers.\n"
           "SB12, SB64 OFF (default). SB11 OFF, or keep CN10-14 empty.", (115.5, 80))
    s.text("Cable J3: 30 cm at most. Cable J4: 15 cm at most.\n"
           "Harness J1: 15 cm at most, SWDIO, SWCLK and SWO each\ntwisted with a ground wire.", (115.5, 84.5))


def main():
    locks = list(ROOT.glob("~*.lck"))
    if locks:
        sys.exit(f"KiCad has this project open ({locks[0].name}); close it first")
    gen_library.build()
    library = Library((LIB, ROOT / "lib" / f"{LIB}.kicad_sym"))
    sheet = Board(PROJECT, "Service port", "A3", library, f"/{uid('Service port', 'file')}", 1)
    for block in (input_block, stm32_block, port_block, can_block, esd_block, swd_block, test_block, notes):
        block(sheet)
    extra = [["sheet_instances", ["path", Str("/"), ["page", Str("1")]]]]
    (ROOT / f"{PROJECT}.kicad_sch").write_text(dump(sheet.tree(REV, DATE, extra)) + "\n", encoding="utf-8", newline="\n")
    pro = ROOT / f"{PROJECT}.kicad_pro"
    if not pro.exists():                          # default KiCad settings, no ERC or DRC severity is changed
        pro.write_text(json.dumps({"meta": {"filename": pro.name, "version": 3}, "sheets": [], "text_variables": {},
                                   "libraries": {"pinned_footprint_libs": [], "pinned_symbol_libs": []}}, indent=2)
                       + "\n", encoding="utf-8", newline="\n")
    for table, kind, suffix in (("sym", "sym_lib_table", ".kicad_sym"), ("fp", "fp_lib_table", ".pretty")):
        (ROOT / f"{table}-lib-table").write_text(
            f'({kind}\n  (version 7)\n  (lib (name "{LIB}")(type "KiCad")'
            f'(uri "${{KIPRJMOD}}/lib/{LIB}{suffix}")(options "")(descr "Parts not in the KiCad libraries"))\n)\n',
            encoding="utf-8", newline="\n")
    print("schematic written")


if __name__ == "__main__":
    main()
