# Review độc lập, board B

Ngày 2026-12-29. Người review là một subagent mới, chỉ nhận mục 2 của đề bài, các thay đổi đã duyệt, netlist, bản vẽ, file PCB và datasheet; không được xem lý do thiết kế. Board được review là commit `8b66859`. Kết quả: 0 lỗi nghiêm trọng, 2 lỗi lớn, 5 lỗi nhỏ.

| # | Mức | Phát hiện và bằng chứng | Xử lý |
|---|---|---|---|
| 1 | Lớn | GND ở hai mặt ngoài sát mép lỗ M3 0.2 mm, thêm một via cách tâm 2.4 mm. Đầu vít có thể cào lớp phủ, nối GND vào khung robot và bỏ qua mạch 1 MΩ, 4.7 nF | **Đã sửa.** Không còn đồng, dây, via trong bán kính 3.7 mm trên F.Cu và B.Cu. `check_routing.py` đo lại; phép đo này báo FAIL đúng trên board cũ |
| 2 | Lớn, chỉ khi đấu sai dây J2 | F1 chỉ nằm trên dây +. Đảo + và −: 24 V vào GND của board, chảy về qua GND của J3, J4 và Nucleo, F1 không đứt. J1 cũng có −24 V | **Không sửa được trên board B** vì dòng đi qua GND. Yêu cầu bắt buộc cho robot: cầu chì ở đầu converter và đo cực tính trước khi cắm. Đã ghi vào schematic và `requirements.md` mục 3 |
| 3 | Nhỏ | CN11, CN12 của Nucleo không gắn sẵn header; schematic không nhắc cầu hàn SB11, SB12, SB64 | **Đã sửa.** Đã ghi vào schematic |
| 4 | Nhỏ | LED KT-0603G đánh số chân 1 là anode, footprint KiCad lấy chân 1 là cathode. Nối điện đúng, nhưng máy có thể đặt ngược | **Đã kiểm khi xuất file.** Thư viện JLCPCB cũng lấy chân 1 là cathode, nên góc xoay đúng. Vẫn xem lại ở ảnh xem trước của JLCPCB |
| 5 | Nhỏ | Không in tên R, C, D, U, L lên board; nhãn cầu chì thiếu loại | **Đã sửa.** In đủ tên 31 linh kiện, nhãn cầu chì là `1 A SLOW 125 V` |
| 6 | Nhỏ | Đường VIN thắt còn 0.9 mm dưới D1 | **Đã sửa một phần.** Dời via GND, điện trở F1 → J1 giảm từ 3.8 xuống 2.5 mΩ. Không xoay D1 như đề nghị: xoay thì pad GND kia lại chắn đường từ D1 tới J1 |
| 7 | Nhỏ, nghi ngờ | VTREF qua 1 kΩ có thể tụt tới ngưỡng của board A | **Bác bỏ.** Đã tính cùng tải của board A: 3.218 V, ngưỡng cao nhất 2.916 V (`calculations.md` mục 5) |

Sau khi sửa, board được đi dây lại và chạy lại mọi kiểm tra. Bản đã sửa chưa được review độc lập lần hai.

## Điều reviewer không kiểm được

- Bản vẽ Molex 43045 và pad Samtec FTSH: đã đối chiếu riêng, trừ bản vẽ riêng của J2 loại 2 chân.
- Cáp J4: ổ cắm không được bịt chân 7, vì header có đủ 10 chân.
- Mã LCSC, tồn kho, chữ trên connector PT, và chất lượng tín hiệu SWD trên cả chuỗi dây.
