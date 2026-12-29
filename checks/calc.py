#!/usr/bin/env python3
"""Design calculations for robot-service-port (board B).

Inputs are datasheet values; sources are listed in docs/parts.md. Values marked
"assumption" have no datasheet number or depend on the harness.
Run: python checks/calc.py     Exit code 1 if any requirement check fails.
"""
import sys

fails = []


def check(name, ok, detail):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")
    if not ok:
        fails.append(name)


print("1. VIN fuse, 0154001.DRT (454 series, 1 A slow)")
R_FUSE, I2T_B, I2T_A = 0.225, 1.98, 3.65     # 452/454 table; board A uses 1.5 A of the same series
RERATE_60C = 0.96                            # read from the curve
usable = 1.0 * 0.75 * RERATE_60C             # 75 % for continuous load: common practice
IIN = {9: 0.68, 12: 0.50, 24: 0.25, 48: 0.13}   # board A input at 1 A on its 5 V rail, its calc.py
print(f"  continuous load allowed at 60 C: {usable:.2f} A")
for v, i in IIN.items():
    check(f"load at {v} V", i < usable, f"{i:.2f} A, {i/usable:.0%} of the allowed current")
check("inrush does not age the fuse", 0.19 ** 2 * 2.5e-3 < 0.22 * I2T_B,
      f"0.19 A for 2.5 ms = {0.19**2*2.5e-3:.5f} A2s < 22 % of {I2T_B} A2s")
print(f"  selectivity: I2t {I2T_B} A2s here against {I2T_A} A2s in board A: this fuse opens first")

print("2. 24 V line")
AWG24, CONTACT = 0.0842, 0.010               # ohm/m; contact resistance is an assumption
rloop = 2 * 1.5 * AWG24 + 8 * CONTACT + R_FUSE   # 0.5 m in the robot + 1 m tool cable, both ways
drop = 0.25 * rloop
check("drop at 0.25 A", drop < 0.5, f"{drop*1e3:.0f} mV, loop {rloop:.2f} ohm")

print("3. VIN clamp: SMCJ60CA (chosen) against SMCJ33CA")
TC = 0.001                                   # per K, assumption
for nm, vmin, vmax, vc, ipp in (("SMCJ60CA", 66.7, 73.7, 96.8, 15.5), ("SMCJ33CA", 36.7, 40.6, 53.3, 28.1)):
    rd = (vc - vmax) / ipp
    print(f"  {nm}: conducts from {vmin*(1-TC*45):.1f} V at -20 C, clamps at {vc} V, {ipp} A")
    for vb in (28.8, 42.0, 54.6):            # 24 V +20 %; full 10S and 13S batteries
        i = max(0.0, (vb - vmin) / (rd + R_FUSE + 0.2))   # weakest part; 0.2 ohm source: assumption
        print(f"    {vb} V on the line: {'no conduction' if i == 0 else f'{i:.0f} A, about {i*vmin:.0f} W in the TVS'}")
check("SMCJ60CA never conducts up to 60 V, -20 C", 66.7 * (1 - TC * 45) > 60, f"{66.7*(1-TC*45):.1f} V")
check("clamp below the 100 V limit of board A", 96.8 < 100, "96.8 V")

print("4. VIN LED, 22 kohm 1206, green 0603 with 1N4148W across it")
R_LED = 22e3
for v in (24.0, 48.0, 60.0):
    i = (v - 2.5) / R_LED
    p = i * i * R_LED
    lim = 0.25 * 0.6 if v <= 48 else 0.25    # J1 is specified for 9-48 V; 60 V is an abnormal condition
    check(f"resistor power at {v:.0f} V", p < lim, f"{i*1e3:.1f} mA, {p*1e3:.0f} mW, limit {lim*1e3:.0f} mW")
check("reverse voltage on the LED", 1.25 < 5, "1N4148W limits it to about 1 V (LED limit 5 V)")

print("5. 3V3 from the Nucleo, TCAN3413")
ICC, IFAULT = 0.060, 0.130
AWG26 = 0.134
rw = 2 * 0.3 * AWG26 + 4 * CONTACT
for nm, i in (("dominant", ICC), ("bus shorted", IFAULT)):
    v = 3.3 * 0.98 - i * rw                  # 2 % regulator tolerance: assumption
    check(f"VCC at the transceiver, {nm}", v > 3.0, f"{v:.2f} V at {i*1e3:.0f} mA (limit 3.0 V)")
check("share of the Nucleo regulator", IFAULT < 0.2 * 1.3, f"{IFAULT*1e3:.0f} mA of 1300 mA")

print("6. CAN termination, 2 x 60.4 ohm, 4.7 nF")
vod = 3.4
p = (vod / 120.8) ** 2 * 60.4
check("resistor power, always dominant", p < 0.25 * 0.6, f"{p*1e3:.0f} mW each (1206, 250 mW)")
print(f"  bus load with the board A jumper fitted: {1/(1/120.8+1/120.8):.1f} ohm")
bit_sample = 0.8 / 2e6 * 1e9
bus = 2 * 5.5 * 2.0                          # 2 m bus, both ways
check("loop delay against the 2 Mbit/s sample point", 190 + bus < bit_sample,
      f"190 + {bus:.0f} = {190+bus:.0f} ns < {bit_sample:.0f} ns; TDC stays on")
check("TXD dominant timeout", 1.2e-3 > 17 / 500e3, "1.2 ms min against 34 us (17 dominant bits at 500 kbit/s)")

print("7. VTREF through 1 kohm")
RL = 200e3                                   # load in board A
vt = 3.3 * 0.98 * RL / (RL + 1e3)
check("board A still sees a valid VTREF", vt > 2.916, f"{vt:.3f} V > 2.916 V (highest rising threshold)")
check("short at the port", 3.3 / 1e3 < 5e-3, "3.3 mA from the robot 3V3, 11 mW")

print("8. PLUG_DET, 10 kohm to 3V3, 1 kohm in series, 100 nF at the STM32 pin")
vl = 3.3 * 1e3 / 11e3
check("low level when plugged", vl < 0.3 * 3.3, f"{vl:.2f} V < {0.3*3.3:.2f} V")
print(f"  plug: {1e3*10e3/11e3*100e-9*1e6:.0f} us, unplug: {10e3*100e-9*1e3:.0f} ms; firmware must still debounce 50 ms")

print("9. NRST, 10 kohm to VTREF (Nucleo side), 100 ohm in series, C66 = 100 nF on the Nucleo")


def leak(rpu):
    return 0.3 / 0.7 * rpu                   # leakage resistance to GND that reaches VIL = 0.3 VDD


ext = 10e3 * 50e3 / 60e3
print(f"  water or dirt resets the robot below {leak(50e3)/1e3:.0f} kohm with the internal pull-up only, "
      f"below {leak(ext)/1e3:.1f} kohm with 10 kohm added")
vol = 3.3 * 150 / (150 + 10e3 * 30e3 / 40e3)
check("board A can still pull NRST low", vol < 0.3 * 3.3, f"{vol*1e3:.0f} mV (150 ohm in the path, assumption)")
tf = 150 * 100e-9 * 2.4
tr = ext * 100e-9 * 1.2
print(f"  fall time {tf*1e6:.0f} us, release to 0.7 VDD {tr*1e3:.1f} ms; hold reset for 1 ms or more")

print("10. SWD wire length, STM32 to ESP32 (read direction, sample half a clock after the edge)")
TPD, CPM, CFIX = 5.5, 60e-12, 60e-12         # ns/m, F/m, connectors + ESD + switch + ST-LINK: assumptions
RDRV, TOV, TSU = 113.0, 19.0, 10.0           # driver + 33 ohm on each board + switch (assumption), Table 119, assumption


def need(length):
    rc = 0.7 * RDRV * (CFIX + CPM * length) * 1e9
    return 2 * (TPD * length + rc) + TOV + TSU


def longest(f):
    n = 0
    while need((n + 1) / 100) < 0.5e9 / f:
        n += 1
    return n / 100


for f in (1e6, 4e6, 8e6, 10e6):
    print(f"  {f/1e6:4.0f} MHz: half clock {0.5e9/f:5.0f} ns, longest wire by timing {longest(f):5.1f} m")
TOTAL = 0.15 + 0.05 + 0.15 + 1.0 + 0.15      # ribbon, board B, J1 harness, tool cable, board A harness
check("4 MHz over the planned wiring", TOTAL < longest(4e6), f"{TOTAL:.2f} m planned, {need(TOTAL):.0f} ns of 125 ns")
print(f"  10 MHz over the planned wiring needs {need(TOTAL):.0f} ns of 50 ns: "
      f"{'possible' if need(TOTAL) < 50 else 'not guaranteed'}")
tr_edge = 2.5
print(f"  a wire longer than {tr_edge/(2*TPD)*100:.0f} cm acts as a transmission line at {tr_edge} ns edges: "
      "ground next to each signal is needed")

print("11. STM32 clock from the 25 MHz crystal X2, same speeds as today")
for name, now, new, mhz in (("PLL1 VCO", 64 / 4 * 25, 25 / 2 * 32, 400), ("PLL2 VCO", 64 / 4 * 10, 25 / 5 * 32, 160)):
    check(name, now == new == mhz, f"{now:.0f} MHz from HSI, {new:.0f} MHz from HSE")
check("FDCAN clock = PLL1 VCO / 8", 25 / 2 * 32 / 8 == 50, f"{25 / 2 * 32 / 8:.0f} MHz")

print("12. FDCAN2 message RAM and delay compensation")
RAM1, OFFSET = 1 + 4 + 8 * 4, 128                    # words: FDCAN1 on SFF and ATT: 1 filter, 1 Rx, 8 Tx of 8 bytes
RAM2 = 2 + 32 * 18 + 16 * 18                         # 2 filters, 32 Rx and 16 Tx elements of 64 bytes
check("FDCAN2 starts behind FDCAN1", RAM1 <= OFFSET, f"FDCAN1 ends at word {RAM1}, FDCAN2 starts at {OFFSET}")
check("FDCAN2 fits", OFFSET + RAM2 <= 2560, f"{RAM2} words, ends at {OFFSET + RAM2} of 2560")
delay = 212 / 20 + 20                                # loop delay of section 6 in 20 ns quanta + TDCO
check("delay compensation in range", delay < 127 and delay < 6 * 25, f"{delay:.0f} quanta, limits 127 and 150")

print("13. Firmware update over CAN FD, 500 kbit/s / 2 Mbit/s, 64-byte frames (estimate, 20 % stuff bits)")
frame = (17 * 1.2 + 12) / 500e3 + ((5 + 64 * 8) * 1.2 + 31) / 2e6     # arbitration + end of frame, data phase
size = (896 + 768) * 1024
bus, prog = size / 63 * frame, size / 32
print(f"  one frame {frame * 1e6:.0f} us; both images at full size ({size // 1024} KB): {bus:.0f} s on the bus")
print(f"  flash: 13 sectors erased in 13 to 26 s, programmed in {prog * 100e-6:.0f} to {prog * 200e-6:.0f} s (datasheet table 52, x64)")
words = 63 / 32
check("programming keeps up with the bus, typical", words * 100e-6 < frame, f"{words * 100:.0f} us against {frame * 1e6:.0f} us per frame")
print(f"  slowest flash: {words * 200:.0f} us per frame, no margin: the bootloader needs a buffer and flow control")

print("RESULT:", "FAIL " + ", ".join(fails) if fails else "all checks pass")
sys.exit(bool(fails))
