# Interfaces

## External interfaces

| Đối tác | Chiều | Mục đích | Spec |
|---|---|---|---|
| Board A qua J1 và ổ PT | vào/ra | Nguồn, CAN, SWD, VTREF, PLUG_DET | [robot-service-port.md](robot-service-port.md) |
| Converter 24 V của robot qua J2 | vào | Nguồn cho máy chẩn đoán | [robot-service-port.md](robot-service-port.md) |
| NUCLEO-H755ZI-Q qua J3, J4 | vào/ra | FDCAN2, PLUG_DET, SWD | [robot-service-port.md](robot-service-port.md) |
| Firmware robot | | Bootloader CAN FD, xử lý PLUG_DET | [firmware-requirements.md](firmware-requirements.md), [can-fd-bootloader-requirements.md](can-fd-bootloader-requirements.md) |

## Protocols

SWD và SWO, CAN FD (bus riêng FDCAN2, không nối CAN motor). Giao thức bootloader:
[can-fd-bootloader-requirements.md](can-fd-bootloader-requirements.md).

## Ports and addresses

Chân J1 và chân Nucleo: [robot-service-port.md](robot-service-port.md). Số chân linh kiện:
[pin-crosscheck.md](pin-crosscheck.md).

## Data formats

N/A: repo phần cứng; định dạng bản tin CAN FD nằm trong tài liệu bootloader. File sản xuất: [fabrication.md](fabrication.md).
