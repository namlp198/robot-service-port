# File sản xuất, board B rev 0.3

Xuất lại ngày 2026-12-29. **Không dùng bộ rev 0.2**: đồng lớp trong quá sát lỗ vít ([review.md](review.md)). So với rev 0.2 chỉ đổi hai lớp trong quanh lỗ vít, số rev in ở mặt dưới, và tên hãng trong BOM; vị trí lắp và mã LCSC giữ nguyên. **Chưa đặt hàng, chưa gửi file cho ai.** Chưa phải bản "sẵn sàng sản xuất": xem mục 5.

## 1. File trong `outputs/fab/`

| File | Nội dung |
|---|---|
| `robot-service-port-gerbers.zip` | 10 Gerber, 2 file khoan (có mạ, không mạ), 1 file job. Bản giải nén ở `gerbers/` |
| `bom.csv` | 34 linh kiện, 23 dòng, có hãng, mã, số LCSC |
| `cpl-jlcpcb.csv` | Vị trí lắp, góc xoay theo thư viện JLCPCB |
| `positions-kicad.csv` | Vị trí lắp, góc xoay theo KiCad, dùng cho xưởng khác |
| `*-drl_map.pdf` | Bản vẽ lỗ khoan để xem |

Thứ tự lớp: `F_Cu.gtl`, `GND.g1`, `PWR.g2`, `B_Cu.gbl`.

## 2. Thông số đặt board

| Mục | Giá trị |
|---|---|
| Kích thước, số lớp | 60 × 45 mm, 4 lớp, dày 1.6 mm |
| Stackup | JLC04161H-7628 (cặp CAN tính theo stackup này) |
| Đồng ngoài / trong | 35 µm / 15.2 µm |
| Bề mặt | ENIG |
| Via | Phủ sơn hai mặt (tented) |
| Dây và khe nhỏ nhất | 0.2 mm / 0.15 mm |
| Lỗ nhỏ nhất | 0.3 mm |
| Lắp ráp | Một mặt (trên) |

## 3. Góc xoay

Dùng `cpl-jlcpcb.csv` cho JLCPCB. **`positions-kicad.csv` sẽ lắp sai 8 linh kiện ở JLCPCB:** U1, D4, D5, D6, J1, J2, J3, J4. Phần chỉnh nằm trong `tools/jlc_placement.yaml`.

Các góc lấy từ vị trí chân trong JLCEDA/EasyEDA Official Library ([lceda.cn](https://lceda.cn/), [easyeda.com](https://easyeda.com)). Đã đặt chân của thư viện theo `cpl-jlcpcb.csv` rồi so với pad trong Gerber: cả 34 linh kiện đúng chân. Lỗ định vị của J1, J2, J3 cũng trùng.

LED D2: thư viện JLCPCB và KiCad đều lấy chân 1 là cathode, nên góc đúng. Chỉ datasheet của LED đánh số ngược.

Vẫn phải nhìn hình xem trước của JLCPCB trước khi xác nhận:

- D2: cathode quay về phía J2 (bên phải).
- D3: cathode quay về bên trái.
- U1, D4, D5, D6, J4: chân 1 trùng dấu trên board.
- J1, J2: miệng connector quay ra mép board.

## 4. Không có trong BOM

- L1 không lắp; R4 và R5 thay cho nó. Pad của L1 vẫn có lỗ quét kem hàn.
- Dây nối vỏ PT vào pad SHELL.
- Đầu cắm và dây cho J1, J2, J3, cáp J4: [parts.md](parts.md).
- J1, J2, J3 là linh kiện xuyên lỗ. Có trong BOM; xưởng hàn hoặc tự hàn thì chọn khi đặt.

## 5. Còn mở

- **Robot phải có cầu chì trên dây + tại converter.** F1 không bảo vệ khi dây J2 bị đấu ngược ([review.md](review.md) mục 2).
- Chưa thử trên phần cứng. Nên làm ít board trước.
- Chưa xác minh: thứ tự dây cáp FFSD-05, bản vẽ riêng của J2 (43045-0200).
- Tồn kho và giá phải kiểm lại trên JLCPCB.
- Các giả định về robot: [requirements.md](requirements.md).

## 6. Xuất lại

```
python tools/export_fab.py
python checks/check_fab.py
```

`export_fab.py` dừng khi DRC có lỗi và thay toàn bộ `outputs/fab/`. `check_fab.py` dựng lại các net chỉ từ Gerber và file khoan, rồi so với schematic; nó cũng so BOM, vị trí lắp và số lỗ.
