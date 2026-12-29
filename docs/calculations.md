# Tính toán, board B

Số liệu do [`checks/calc.py`](../checks/calc.py) sinh ra, kết quả đầy đủ ở [`calc-output.txt`](calc-output.txt). Mục ghi "giả định" chưa có số datasheet hoặc phụ thuộc dây.

## 1. Cầu chì VIN 1 A

| VIN | Dòng vào board A (đường 5 V tải 1 A) | So với mức cho phép 0.72 A |
|---|---|---|
| 9 V | 0.68 A | 94 % |
| 12 V | 0.50 A | 69 % |
| **24 V** | **0.25 A** | **35 %** |
| 48 V | 0.13 A | 18 % |

- 0.72 A là 75 % định mức, giảm thêm 4 % ở 60 °C.
- Dòng nạp khi cắm nóng 0.19 A trong 2.5 ms, không làm mỏi cầu chì.
- I²t 1.98 A²s, nhỏ hơn 3.65 A²s của board A, nên **cầu chì trong robot đứt trước** khi board A chập. Vì vậy chọn loại thay được.
- Sụt áp trên cầu chì và 3 m dây 24 AWG (đi và về): 0.14 V.

## 2. Kẹp áp và LED

- SMCJ60CA không dẫn tới 63.7 V ở −20 °C, kẹp 96.8 V. Thấp hơn giới hạn 100 V của board A.
- SMCJ33CA kẹp 53.3 V nhưng dẫn khoảng 20 A nếu đường nguồn là 54.6 V, 6 A nếu là 42 V.
- LED: 1.0 mA ở 24 V. Trở 22 kΩ, 250 mW, tỏa 21 mW ở 24 V, 94 mW ở 48 V, 150 mW ở 60 V (bất thường).

## 3. Nguồn 3V3 lấy từ Nucleo

| Trạng thái | Dòng | VCC tại transceiver (cần từ 3.0 V) |
|---|---|---|
| Phát dominant | 60 mA | 3.23 V |
| Bus bị chập | 130 mA | 3.22 V |

Bộ ổn áp của Nucleo cấp tối đa 1300 mA cho cả board. Giả định: dung sai 2 %, dây 30 cm 26 AWG.

## 4. CAN FD

- Trễ vòng của transceiver tối đa 190 ns, cộng 2 m cáp là 212 ns. Điểm lấy mẫu data ở 2 Mbit/s là 400 ns. Vẫn bật TDC.
- Mỗi điện trở 60.4 Ω chịu tối đa 48 mW. Dùng loại 1206 250 mW, cùng mã với board A.
- Board A phải gắn jumper kết thúc để bus có 120 Ω ở cả hai đầu.

## 5. VTREF, PLUG_DET, NRST

| Đường | Kết quả |
|---|---|
| VTREF qua 1 kΩ | Board A thấy 3.22 V, ngưỡng bật cao nhất 2.92 V. Chập ở cổng: 3.3 mA |
| PLUG_DET | Mức thấp 0.30 V, cần dưới 0.99 V. Firmware lọc 50 ms |
| NRST | Board A kéo xuống 65 mV. Nhả reset mất khoảng 1 ms, nên giữ reset từ 1 ms trở lên |
| Rò từ NRST xuống GND đủ gây reset | Dưới 21 kΩ nếu chỉ có pull-up trong STM32, dưới 3.6 kΩ khi thêm 10 kΩ |

## 6. Chiều dài dây SWD

Chiều đọc là chiều khó nhất: xung clock đi tới STM32, dữ liệu trả về sau tối đa 19 ns (datasheet STM32H755 bảng 119).

| Tần số | Tổng dây tối đa theo định thời |
|---|---|
| 1 MHz | 22.5 m |
| 4 MHz | 4.2 m |
| 8 MHz | 1.2 m |
| 10 MHz | 0.6 m |

Dây dự kiến từ STM32 tới ESP32 dài 1.5 m, gồm 1 m cáp máy.

- **Đề xuất:** cáp CN5 → board B tối đa 15 cm, board B → ổ PT tối đa 15 cm. Bắt đầu ở 1 MHz, làm việc ở 4 MHz. 10 MHz không bảo đảm.
- Định thời không phải giới hạn chính. Dây dài hơn khoảng 23 cm bắt đầu phản xạ và nhiễu chéo với cạnh 2.5 ns, nên mỗi dây SWDIO, SWCLK, SWO phải xoắn với một dây GND.
- Giả định: 5.5 ns/m, 60 pF/m, 60 pF cố định, ngõ ra 113 Ω (gồm 33 Ω trên mỗi board), ESP32 cần 10 ns.

## 7. Clock, Message RAM và thời gian nạp

Dùng cho hai tài liệu yêu cầu firmware. Script mục 11, 12, 13.

| Đại lượng | Kết quả | Giới hạn |
|---|---|---|
| PLL1 VCO từ X2 25 MHz (M 2, N 32) | 400 MHz, như hiện nay | - |
| PLL2 VCO từ X2 (M 5, N 32) | 160 MHz, như hiện nay | - |
| Message RAM của FDCAN2 | word 128 tới 994 | 2560 word |
| Bù trễ transceiver | 31 đơn vị | 127 |
| Một khung 64 byte | 390 µs | - |
| Truyền 1664 KB | 11 s | - |
| Xóa 13 sector | 13–26 s | - |
| Ghi flash cho mỗi khung | 197 µs, chậm nhất 394 µs | 390 µs |

Ghi chậm nhất không kịp tốc độ bus, nên bootloader cần bộ đệm và điều khiển luồng. Giả định: 20 % bit nhồi, chưa tính giao thức.
