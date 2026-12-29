# Linh kiện chính, board B

Đã mở đọc datasheet, trừ mục ghi `CHƯA XÁC MINH`. Tồn kho và giá (USD) lấy ngày 2026-12-29 từ jlcsearch.tscircuit.com, không phải từ JLCPCB trực tiếp; kiểm lại trước khi đặt.

## 1. Bảng chọn

| Chức năng | Mã đầy đủ | Lý do chính | LCSC / tồn / giá | Datasheet |
|---|---|---|---|---|
| Ổ trên vỏ robot | Amphenol PT02E-14-19S | Tiếp điểm cái, 19 vị trí, cặp với PT06E-14-19P(SR) của board A. 7.5 A mỗi tiếp điểm, từ 500 lần cắm, −55 đến 125 °C | Không có ở LCSC; khoảng 25–46 | [Amphenol PT](https://mm.digikey.com/Volume0/opasdata/d220001/medias/docus/6375/Amphenol%20PT%20Series%20MIL-DTL-26482%20Series%20I.pdf) |
| J1 trên board | Molex 43045-1600 | Giống board A, cùng bảng chân | C277731 / 1219 / 1.53 | Bản vẽ SD-43045-001, đã đối chiếu ở board A |
| J2, VIN 24 V | Molex 43045-0200 | Micro-Fit 2 chân, có khóa, 8.5 A | C122431 / 16811 / 0.42 | [Trang mã của Molex](https://www.es.co.th/Schemetic/PDF/430450200.PDF). Kích thước lấy từ bản vẽ họ SD-43045-001; `CHƯA XÁC MINH` bản vẽ riêng của loại 2 chân |
| J3, tới STM32 | JST B08B-XASK-1-A | 2.5 mm, có khóa, 3 A, 250 V, −25 đến 85 °C. Khác họ với J2 nên không cắm nhầm 24 V vào 3.3 V | C491710 / 7855 / 0.19 | [JST XA](https://www.lcsc.com/datasheet/C491710.pdf) |
| Đầu dây cho J3 | JST XAP-08V-1, SXA-001T-P0.6 | Dây 28–22 AWG | C264025, C246759 | như trên |
| J4, SWD | Samtec FTSH-105-01-L-DV-K | MIPI10, khớp CN5 của Nucleo | C5155080 / 4069 / 1.43 | [Samtec FTSH](https://suddendocs.samtec.com/catalog_english/ftsh_smt.pdf) |
| Cáp J4 → CN5 | Samtec FFSD-05-D-06.00-01-N | 10 chân, 15 cm, −40 đến 105 °C. Thứ tự dây 1:1 `CHƯA XÁC MINH`, đo thông mạch trước khi cắm; ổ cắm không được bịt chân 7 | khoảng 6 | [Samtec FFSD](https://suddendocs.samtec.com/catalog_english/ffsd.pdf) |
| Cầu chì và đế | Littelfuse 0154001.DRT | 1 A chậm, 125 V DC, cắt 50 A; thay được không cần hàn. I²t 1.98 A²s, 0.225 Ω | C206909 / 1312 / 1.59 | [154](https://www.lcsc.com/datasheet/C206909.pdf), [452/454](https://www.lcsc.com/datasheet/C44669.pdf) |
| TVS VIN | SMCJ60CA | Giống board A. So với SMCJ33CA ở mục 2. Hàng thật là BORN, BOM ghi nhầm Bourns; [thông số giống](https://datasheet.lcsc.com/datasheet/pdf/2fbf12c65b5205f8a570dec2e320393c.pdf?productCode=C511910) | C511910 / 7037 / 0.20 | [Bourns](https://www.bourns.com/docs/Product-Datasheets/SMCJ.pdf) |
| CAN transceiver | TCAN3413DR | 3.3 V, 8 Mbit/s, bus ±58 V, STB tự kéo lên, rò 5 µA khi mất nguồn | C22433320 / 1207 / 1.09 | [TI](https://www.ti.com/lit/ds/symlink/tcan3413.pdf) |
| ESD CAN | ESD2CANFD24DBZR | ±24 V, 2.5 pF | C20345391 / 2409 / 0.18 | [TI, bản -Q1](https://www.ti.com/lit/ds/symlink/esd2can24-q1.pdf) |
| ESD tín hiệu ×2 | TPD4E05U06DQAR | 5.5 V, khoảng 0.5 pF. SWDIO, SWCLK, SWO, NRST, VTREF, PLUG_DET, dư 2 kênh | C138714 / 93527 / 0.08 | [TI](https://www.ti.com/lit/ds/symlink/tpd4e05u06.pdf) |
| Cuộn chống nhiễu CAN (không lắp) | ACT45B-510-2P-TL003 | Chừa chỗ, lắp 0 Ω | C76584 | [TDK](https://product.tdk.com/system/files/dam/doc/product/emc/emc/cmf_cmc/catalog/cmf_automotive_signal_act45b_en.pdf) |
| LED báo VIN | KT-0603G (KENTO) | Xanh lá, giống board A | C12624 | [LCSC](https://www.lcsc.com/datasheet/C12624.pdf) |
| Diode song song LED | 1N4148W | Giữ áp ngược LED khoảng 1 V khi đấu ngược VIN. Hàng thật là Semtech, BOM ghi nhầm CJ | C81598 / 2669247 / 0.01 | [LCSC](https://www.lcsc.com/datasheet/C81598.pdf) |
| Trở LED | 1206W4F2202T5E | 22 kΩ, 0.25 W, 200 V | C25830 / 25365 | Cùng họ với [C17902](https://www.lcsc.com/datasheet/C17902.pdf) |

Các R, C nhỏ còn lại dùng lại mã của board A.

## 2. Các lựa chọn đã so sánh

| Mục | Chọn | Không chọn | Lý do |
|---|---|---|---|
| TVS | SMCJ60CA | SMCJ33CA (kẹp 53 V) | Nếu một robot có đường nguồn 42–55 V, loại 33 V dẫn liên tục và quá nhiệt. Loại 60 V không dẫn, dùng chung mã với board A |
| Cầu chì | 154, có đế | 0452001.MRL hàn chết | Cầu chì này đứt trước cầu chì của board A, nên phải thay được ngay tại robot |
| Loại cầu chì | Chậm (`.DRT`) | Nhanh (`.DR`) | Chịu dòng nạp khi cắm nóng |
| Header SWD | FTSH-105, MIPI10 | FTSH-107, STDC14 như đề bài | CN5 của Nucleo chỉ có 10 chân |
| Header STM32 | JST XA | Micro-Fit 2×4 | Chỉ cần một dụng cụ bấm nhưng cùng họ với VIN, dễ cắm nhầm |

## 3. Thư viện KiCad 10.0.7

- Footprint có sẵn: `Fuseholder_Littelfuse_Nano2_154x`, `JST_XA_B08B-XASK-1-A`.
- Dùng lại từ board A: symbol TCAN3413, ESD2CANFD24, ACT45B, J1; footprint ACT45B và J1 sát mép board.
- J2 là bản sao footprint KiCad `43045-0200`, chỉ cắt silkscreen ngoài mép board.
- Tạo mới: footprint FTSH-105 theo pad 2.79 × 0.74 mm của bản vẽ Samtec (của KiCad là 2.4 mm).
- Bảng đối chiếu số chân: [`pin-crosscheck.md`](pin-crosscheck.md).
