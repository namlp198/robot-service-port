# robot-service-port

## Purpose

Board B: cổng dịch vụ lắp trong robot, cặp với máy chẩn đoán board A (`robot-service-probe`).

Trạng thái: đã duyệt Cổng 4, đã xuất file sản xuất rev 0.3 (lùi đồng lớp trong quanh lỗ vít, sửa BOM). **Chưa đặt hàng**, chưa thử trên phần cứng.

- [Schematic PDF](outputs/schematic.pdf), [kết quả ERC](outputs/erc.rpt)
- [Đặt linh kiện, stackup, luật thiết kế](docs/layout.md), [bản vẽ có tên linh kiện](outputs/board-placement.pdf)
- [Bốn lớp đồng](outputs/board-copper.pdf), [kết quả DRC](outputs/drc.rpt), [review độc lập](docs/review.md)
- [File sản xuất](docs/fabrication.md)
- Ảnh: [mặt trên](outputs/board-top.png), [mặt dưới](outputs/board-bottom.png), [3D](outputs/board-3d.png)
- [**Lắp vào robot**](docs/robot-service-port.md), [bring-up](docs/bringup.md)
- [Yêu cầu bootloader CAN FD](docs/can-fd-bootloader-requirements.md), [yêu cầu firmware](docs/firmware-requirements.md)
- [Yêu cầu, điểm mâu thuẫn, câu hỏi còn mở](docs/requirements.md)
- [Linh kiện](docs/parts.md), [đối chiếu số chân](docs/pin-crosscheck.md)
- [Tính toán](docs/calculations.md), [kết quả script](docs/calc-output.txt)
- [Sơ đồ khối](docs/block-diagram.md)

## Build and run

Repo phần cứng, không có bước biên dịch: "build" là chạy lại các phép kiểm dưới đây. CI chạy chúng trên mỗi push và PR ([ci.yml](.github/workflows/ci.yml)).

Cần KiCad 10 và Python 3 có PyYAML.

| Lệnh | Kiểm gì |
|---|---|
| `kicad-cli sch erc --severity-all --exit-code-violations robot-service-port.kicad_sch` | ERC mặc định |
| `python checks/check_erc_full.py` | ERC, bật thêm 4 phép kiểm KiCad tắt sẵn |
| `python checks/check_netlist.py` | Từng chân so với `checks/expected_nets.yaml` |
| `python checks/test_check_netlist.py` | Cố ý nối sai trong bản sao tạm, script phải báo lỗi |
| `python checks/check_mating.py` | J1 khớp J1 của board A (cần `../robot-service-probe`) |
| `python checks/check_pins.py` | Số chân datasheet, symbol, pad |
| `kicad-cli pcb drc --schematic-parity --severity-all --exit-code-violations robot-service-port.kicad_pcb` | DRC mặc định |
| `python checks/check_drc_full.py` | DRC, bật thêm 5 phép kiểm KiCad tắt sẵn |
| `<python của KiCad> checks/check_routing.py` | GND, SWD, CAN, lỗ bắt vít, điện trở đường nguồn (cần Node.js) |
| `node checks/impedance.mjs` | Trở kháng cặp CAN |
| `<python của KiCad> checks/check_placement.py` | Đo khoảng cách linh kiện |
| `python checks/check_bom.py` | Mã nhà sản xuất và mã LCSC |
| `python checks/check_fab.py` | Dựng lại net từ Gerber, so với schematic; so BOM và vị trí lắp (cần Node.js) |
| `python checks/calc.py` | Tính toán |

Schematic do `tools/gen_schematic.py` vẽ, board do `tools/gen_board.py` dựng và `tools/route_board.py` đi dây. Chạy lại script sẽ **ghi đè** mọi sửa đổi làm bằng tay trong KiCad. `tools/export_fab.py` tạo lại file sản xuất.
