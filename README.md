# robot-service-port

Board B: cổng dịch vụ lắp trong robot, cặp với máy chẩn đoán board A (`robot-service-probe`).

Trạng thái: đang ở Cổng 2. Đã có schematic, **chưa có PCB**, chưa dùng để sản xuất.

- [Schematic PDF](outputs/schematic.pdf), [kết quả ERC](outputs/erc.rpt)
- [Yêu cầu, điểm mâu thuẫn, câu hỏi còn mở](docs/requirements.md)
- [Linh kiện](docs/parts.md), [đối chiếu số chân](docs/pin-crosscheck.md)
- [Tính toán](docs/calculations.md), [kết quả script](docs/calc-output.txt)
- [Sơ đồ khối](docs/block-diagram.md)

## Chạy lại các phép kiểm

Cần KiCad 10 và Python 3 có PyYAML.

| Lệnh | Kiểm gì |
|---|---|
| `kicad-cli sch erc --severity-all --exit-code-violations robot-service-port.kicad_sch` | ERC mặc định |
| `python checks/check_erc_full.py` | ERC, bật thêm 4 phép kiểm KiCad tắt sẵn |
| `python checks/check_netlist.py` | Từng chân so với `checks/expected_nets.yaml` |
| `python checks/test_check_netlist.py` | Cố ý nối sai trong bản sao tạm, script phải báo lỗi |
| `python checks/check_mating.py` | J1 khớp J1 của board A (cần `../robot-service-probe`) |
| `python checks/check_pins.py` | Số chân datasheet, symbol, pad |
| `python checks/check_bom.py` | Mã nhà sản xuất và mã LCSC |
| `python checks/calc.py` | Tính toán |

Schematic do `tools/gen_schematic.py` vẽ. Chạy lại script sẽ **ghi đè** mọi sửa đổi làm bằng tay trong KiCad.
