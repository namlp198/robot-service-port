# Architecture

## Context

Board cổng dịch vụ gắn trong robot (board B). Nối NUCLEO-H755ZI-Q và đường 24 V của robot ra một ổ
PT02E-14-19S trên vỏ, để máy chẩn đoán board A (repo `robot-service-probe`) cắm vào. Sơ đồ khối:
[block-diagram.md](block-diagram.md); cách lắp: [robot-service-port.md](robot-service-port.md).

## Modules

| Khối | Trách nhiệm |
|---|---|
| 24 V (J2, F1, D1, LED) | Cầu chì, chống xung, báo còn điện |
| CAN (U1, L1, R6, R7, D4) | Transceiver TCAN3413, kết thúc bus cố định, ESD |
| SWD (J4, R8-R13, D5, D6) | Điện trở nối tiếp và ESD cho SWD, SWO, NRST, VTREF, PLUG_DET |
| Đầu nối (J1, J3, J5) | J1 ra ổ PT, J3 tới Nucleo, J5 vỏ ổ PT |

Một sheet schematic: `robot-service-port.kicad_sch`.

## Folder structure

| Thư mục | Nội dung |
|---|---|
| gốc | Project KiCad: schematic, board |
| `lib/` | Footprint riêng của project |
| `tools/` | Script dựng schematic, board, đi dây, xuất file sản xuất |
| `checks/` | Script kiểm tra và dữ liệu đối chiếu viết tay |
| `docs/` | Tài liệu |
| `outputs/` | PDF, ảnh, báo cáo ERC/DRC, `fab/` chứa file sản xuất |

## Internal communication

Không có vi điều khiển trên board: tín hiệu đi thẳng giữa J1, J3 và J4 qua linh kiện bảo vệ; TCAN3413 nối TXD, RXD và
STB về J3. Chi tiết: [block-diagram.md](block-diagram.md).
