# Đối chiếu chân: datasheet ↔ symbol ↔ footprint

Do `python checks/check_pins.py --write` sinh ra từ `checks/datasheet_pins.yaml` (gõ tay từ datasheet).
Đã so số chân và tên chân. Vị trí và kích thước pad sẽ kiểm ở Giai đoạn 3.

## U1: TCAN3413DR

Nguồn: TI TCAN3413, D package, tr. 3. Footprint: `Package_SO:SOIC-8_3.9x4.9mm_P1.27mm`

| Chân | Datasheet | Symbol | Pad | |
|---|---|---|---|---|
| 1 | TXD | TXD | 1 | ✓ |
| 2 | GND | GND | 2 | ✓ |
| 3 | VCC | VCC | 3 | ✓ |
| 4 | RXD | RXD | 4 | ✓ |
| 5 | VIO | VIO | 5 | ✓ |
| 6 | CANL | CANL | 6 | ✓ |
| 7 | CANH | CANH | 7 | ✓ |
| 8 | STB | STB | 8 | ✓ |

## L1: ACT45B-510-2P

Nguồn: TDK ACT45B (windings 1-4 and 2-3), tr. 3. Footprint: `service_port:CMC_TDK_ACT45B`

| Chân | Datasheet | Symbol | Pad | |
|---|---|---|---|---|
| 1 | 1 | 1 | 1 | ✓ |
| 2 | 2 | 2 | 2 | ✓ |
| 3 | 3 | 3 | 3 | ✓ |
| 4 | 4 | 4 | 4 | ✓ |

## D4: ESD2CANFD24DBZR

Nguồn: TI ESD2CANFD24-Q1, DBZ package, tr. 3. Footprint: `Package_TO_SOT_SMD:SOT-23`

| Chân | Datasheet | Symbol | Pad | |
|---|---|---|---|---|
| 1 | IO | IO | 1 | ✓ |
| 2 | IO | IO | 2 | ✓ |
| 3 | GND | GND | 3 | ✓ |

## D5, D6: TPD4E05U06DQAR

Nguồn: TI TPD4E05U06, DQA package, tr. 4. Footprint: `Package_SON:USON-10_2.5x1.0mm_P0.5mm`

| Chân | Datasheet | Symbol | Pad | |
|---|---|---|---|---|
| 1 | D1+ | D1+ | 1 | ✓ |
| 2 | D1- | D1- | 2 | ✓ |
| 3 | GND | GND | 3 | ✓ |
| 4 | D2+ | D2+ | 4 | ✓ |
| 5 | D2- | D2- | 5 | ✓ |
| 6 | NC | NC | 6 | ✓ |
| 7 | NC | NC | 7 | ✓ |
| 8 | GND | GND | 8 | ✓ |
| 9 | NC | NC | 9 | ✓ |
| 10 | NC | NC | 10 | ✓ |

## J1: 43045-1600

Nguồn: Molex 43045-1600, drawing SD-43045-001; contacts from docs/j1-harness.md of board A, tr. -. Footprint: `service_port:MicroFit_43045-1600_BoardEdge`

| Chân | Datasheet | Symbol | Pad | |
|---|---|---|---|---|
| 1 | VIN | P1_VIN | 1 | ✓ |
| 2 | GND | 3_GND | 2 | ✓ |
| 3 | CANH | 1_CANH | 3 | ✓ |
| 4 | GND | 6_GND | 4 | ✓ |
| 5 | UART in | 4_UART_in | 5 | ✓ |
| 6 | SWO | 11_SWO | 6 | ✓ |
| 7 | GND | 8_GND | 7 | ✓ |
| 8 | SWDIO | 7_SWDIO | 8 | ✓ |
| 9 | GND | P2_GND | 9 | ✓ |
| 10 | PLUG_DET | 14_PLUG_DET | 10 | ✓ |
| 11 | CANL | 2_CANL | 11 | ✓ |
| 12 | VTREF | 13_VTREF | 12 | ✓ |
| 13 | UART out | 5_UART_out | 13 | ✓ |
| 14 | NRST | 12_NRST | 14 | ✓ |
| 15 | GND | 10_GND | 15 | ✓ |
| 16 | SWCLK | 9_SWCLK | 16 | ✓ |

## J3: B08B-XASK-1-A

Nguồn: JST XA, B08B-XASK-1-A; signal order from docs/requirements.md, tr. 3. Footprint: `Connector_JST:JST_XA_B08B-XASK-1-A_1x08_P2.50mm_Vertical`

| Chân | Datasheet | Symbol | Pad | |
|---|---|---|---|---|
| 1 | 3V3 | Pin_1 | 1 | ✓ |
| 2 | GND | Pin_2 | 2 | ✓ |
| 3 | FDCAN2_TX | Pin_3 | 3 | ✓ |
| 4 | GND | Pin_4 | 4 | ✓ |
| 5 | FDCAN2_RX | Pin_5 | 5 | ✓ |
| 6 | GND | Pin_6 | 6 | ✓ |
| 7 | CAN_STB | Pin_7 | 7 | ✓ |
| 8 | PLUG_DET | Pin_8 | 8 | ✓ |

## J4: FTSH-105-01-L-DV-K

Nguồn: ST UM2408 Rev 6 table 4, MIPI-10 column (STDC14 pin minus 2); MB1363 D-01 sheet 9, tr. 17-18. Footprint: `service_port:PinHeader_2x05_P1.27mm_Samtec_FTSH-105`

| Chân | Datasheet | Symbol | Pad | |
|---|---|---|---|---|
| 1 | T_VCC | VTref | 1 | ✓ |
| 2 | T_SWDIO | SWDIO/TMS | 2 | ✓ |
| 3 | GND | GND | 3 | ✓ |
| 4 | T_SWCLK | SWCLK/TCK | 4 | ✓ |
| 5 | GND | GND | 5 | ✓ |
| 6 | T_SWO | SWO/TDO | 6 | ✓ |
| 7 | T_JRCLK (not used) | KEY | 7 | ✓ |
| 8 | T_JTDI | NC/TDI | 8 | ✓ |
| 9 | GNDDetect | GNDDetect | 9 | ✓ |
| 10 | T_NRST | ~{RESET} | 10 | ✓ |
