# Lắp cổng dịch vụ vào robot

Dành cho đội thiết kế robot. Cổng gồm ổ PT trên vỏ robot, board B, và dây nối tới Nucleo và đường 24 V. Máy chẩn đoán (board A) cắm vào ổ PT.

## 1. Việc robot bắt buộc phải có

| # | Yêu cầu | Trạng thái |
|---|---|---|
| 1 | Công tắc **ngắt nguồn motor bằng phần cứng**, dùng trước khi debug hoặc nạp | **Chưa có.** Kế hoạch fwhub mục 6.1 ghi robot không cắt được nguồn motor khi nạp |
| 2 | Tín hiệu báo cho STM32 biết nguồn motor **đã ngắt thật** | Chưa có, xem mục 3 |
| 3 | Đường 24 V của cổng **còn điện khi nguồn motor đã ngắt** | Chưa xác nhận |
| 4 | Cầu chì trên dây + **ngay tại converter** | Chưa xác nhận |
| 5 | STM32 chạy bằng thạch anh X2, không phải HSI | Chưa làm |
| 6 | Mở được vỏ để tháo JP1 và cắm USB vào ST-LINK (CN1) của Nucleo, dùng khi cứu robot bằng Flash Station (mục 7) | Chưa xác nhận |

Thiếu mục 1 hoặc 3 thì không có trạng thái nào vừa an toàn vừa nạp được firmware.

## 2. Nguồn 24 V

- Lấy từ **đầu ra 24 V của converter**, không lấy từ pin.
- Dòng: máy dùng khoảng 0.25 A, đỉnh dưới 0.5 A. Chừa ít nhất 0.3 A liên tục.
- J2: chân 1 là +24 V, chân 2 là GND. Dây 24 AWG trở lên, xoắn đôi.
- **Cầu chì tại converter** chọn theo cỡ dây, lớn hơn 1 A để F1 trên board B đứt trước. F1 chỉ nằm trên dây +, nên không cắt được dòng khi J2 bị đấu ngược: dòng đó về qua GND của Nucleo.
- Dòng ngắn mạch của nguồn phải dưới 50 A, mức cắt tối đa của F1.
- F1 thay được bằng tay: Littelfuse 0454001 (1 A chậm, 125 V). Không thay bằng loại nhanh hay loại lớn hơn. Đèn `24 V OK` tắt nghĩa là mất 24 V hoặc F1 đứt.

## 3. An toàn

- **Cổng này không phải chức năng an toàn và không thay E-stop.**
- Khi debugger dừng CPU, firmware không gửi lệnh dừng được nữa và watchdog cũng đứng. Vì vậy phải ngắt nguồn motor bằng phần cứng **trước**, không dựa vào firmware.
- **PC10 không phải là ngắt nguồn.** Trên SFF và ATT, chân này khóa driver khi ở mức cao, do firmware điều khiển.
- Khi STM32 reset, PC10 thả nổi. Cần điện trở kéo lên để driver ở trạng thái khóa. Chưa biết trên robot hoặc trong driver đã có chưa: **phải đo**.
- Trên MFF, PC10 là SPI3_SCK, không phải chân khóa driver.
- **Tín hiệu báo motor đã ngắt:** đề xuất dùng tiếp điểm phụ của công tắc ngắt, hoặc đo điện áp đường motor qua mạch cách ly, đưa vào một chân GPIO còn trống. Đứt dây phải được hiểu là "chưa ngắt". Chưa chọn chân.
- Bus CAN của cổng (FDCAN2) **không bao giờ nối** với CAN motor (FDCAN1).

## 4. Gắn board B

- Board 60 × 45 mm, 4 lỗ 3.2 mm cho vít M3, cách mép 3.5 mm: tâm lỗ cách nhau 53 × 38 mm.
- Quanh lỗ không có đồng trong bán kính 3.7 mm ở hai mặt. Đầu vít, vòng đệm và trụ đỡ **không quá 7 mm đường kính**, kể cả khi bằng kim loại.
- Mặt trên hướng ra ngoài để cắm dây, thay cầu chì và đo.
- J1 ở cạnh trái, J2 cạnh dưới, J3 cạnh phải, J4 ở mặt trên. Chừa chỗ cho đầu cắm và đường cong của dây. Không lấy kích thước từ ảnh 3D, vì connector trong ảnh là khối đơn giản.
- Đặt gần ổ PT hơn là gần Nucleo, vì dây tới ổ PT tối đa 15 cm. Cố định dây để rung không kéo vào connector.

## 5. Ổ PT tới J1

Ổ trên vỏ: Amphenol **PT02E-14-19S**, tiếp điểm cái, nên khi không cắm máy cũng không hở chân có điện. **Phải có nắp che** khi không dùng. Đầu dây trên J1: Molex Micro-Fit 2 × 8 cặp với 43045-1600.

| Tiếp điểm | Tín hiệu | Chữ PT | J1 | Xoắn với |
|---|---|---|---|---|
| P1 | VIN 24 V | D | 1 | B |
| P2 | GND nguồn | B | 9 | D |
| 1 | CANH | L | 3 | M |
| 2 | CANL | M | 11 | L |
| 3 | GND | P | 2 | - |
| 4, 5 | UART, **không đấu dây** | H, J | 5, 13 | - |
| 6 | GND | F | 4 | N |
| 7 | T_SWDIO | U | 8 | V |
| 8 | GND | V | 7 | U |
| 9 | T_SWCLK | G | 16 | S |
| 10 | GND | S | 15 | G |
| 11 | T_SWO | N | 6 | F |
| 12 | T_NRST | T | 14 | - |
| 13 | VTREF | A | 12 | - |
| 14 | PLUG_DET | K | 10 | - |
| - | Để trống | C, E, R | - | - |
| Vỏ | Vỏ kim loại của ổ | vỏ | pad `SHELL` (J5) | - |

- **Không nối vỏ ổ PT vào GND.** Board B đã nối qua 1 MΩ và 4.7 nF. Nếu ổ PT gắn vào khung kim loại thì khung cũng nối với `SHELL`; điều này được phép.
- UART để trống vì PD8 và PD9 đang là USART3 của LoRa.
- Đo thông mạch từng dây trước khi cắm. `VIN` không được thông với bất kỳ chân nào khác.

### Chiều dài dây tối đa

| Đoạn | Tối đa |
|---|---|
| CN5 của Nucleo → J4 | 15 cm |
| J1 → ổ PT | 15 cm |
| Nucleo → J3 | 30 cm |
| Cáp của máy | 1 m |

- **Vì sao SWD phải ngắn:** ở chiều đọc, xung clock phải đi tới STM32 rồi dữ liệu mới quay về, tất cả trong nửa chu kỳ clock. Với tổng 1.5 m như trên, 4 MHz cần 69 ns trong 125 ns cho phép.
- Giới hạn định thời ở 4 MHz là 4.2 m, nhưng dây từ khoảng 23 cm đã gây phản xạ và nhiễu chéo. Vì vậy mỗi dây SWDIO, SWCLK, SWO phải **xoắn với một dây GND riêng**.
- 10 MHz không bảo đảm. Số liệu: [calculations.md](calculations.md) mục 6.

## 6. Nối với NUCLEO-H755ZI-Q

### 6.1 J3, tín hiệu và 3.3 V

| J3 | Tín hiệu | STM32 | Nucleo |
|---|---|---|---|
| 1 | +3V3 | - | CN11-16 |
| 2 | GND | - | CN11-20 |
| 3 | FDCAN2_TX | PB6, AF9 | CN12-17 |
| 4 | GND | - | CN12-20 |
| 5 | FDCAN2_RX | PB12, AF9 | CN12-16 |
| 6 | GND | - | CN12-9 |
| 7 | CAN_STB | PC7 | CN12-19 |
| 8 | PLUG_DET | PB15 | CN12-26 |

- CN11 và CN12 **không gắn sẵn header**: phải hàn header hoặc hàn dây.
- **CN11-18, ngay cạnh chân 3V3, là 5 V.** Cắm lệch một hàng sẽ hỏng board B và có thể cả STM32.
- SB12, SB64 để hở (mặc định). SB11 gỡ, hoặc giữ nguyên và không cắm gì vào CN10-14.
- Board B lấy tối đa 130 mA từ 3V3. Cộng số này vào dòng của Nucleo.

### 6.2 J4, SWD

- Cáp dẹt 10 chân (MIPI10) hai đầu giống nhau, chân 1 vào chân 1. Đề xuất Samtec FFSD-05-D-06.00-01-N; thứ tự dây 1:1 `CHƯA XÁC MINH`, đo trước khi cắm.
- Không dùng cáp có chân 7 bị bịt.
- CN5 của Nucleo là MIPI10, không phải STDC14.
- CN5 không có CAN, nên CAN đi qua J3.

### 6.3 Việc phải làm trên Nucleo

**Làm đúng thứ tự**, vì sau khi gắn JP1 thì ST-LINK không nạp được nữa.

1. **Thạch anh X2.** Hàn X2 25 MHz (UM2408 đề xuất NDK NX2016SA-25MHz-EXS00A-CS11321), C74 và C76 5.1 pF. SB3, SB4 ON; SB71, SB72, SB90 OFF. Nguồn mặc định là 8 MHz từ ST-LINK, sẽ mất khi gắn JP1.
2. **Nạp firmware dùng HSE** và kiểm tra. Cấu hình PLL: [firmware-requirements.md](firmware-requirements.md) mục 2.1.
3. **Nguồn ngoài.** Khi gắn JP1, dự kiến Nucleo mất nguồn từ USB của ST-LINK. Cấp bằng một trong hai cách (UM2408 mục 7.4):

| Nguồn | Chân | Điện áp | Giới hạn | JP2 |
|---|---|---|---|---|
| 5V_EXT | CN11-6 | 4.75–5.25 V | 500 mA | 5-6 |
| VIN | CN8-15, CN11-24 | 7–11 V | 250–800 mA tùy điện áp | 3-4 |

4. **Gắn JP1** (`STLINK NRST`) để ST-LINK vào reset, không tranh SWD với máy. Đo lại 3V3.

**VIN của Nucleo tối đa 11 V. Không nối 24 V của cổng vào đó.**

### 6.4 Chân robot phải dời, chỉ với MFF

| Tín hiệu | Cũ | Mới | Lý do |
|---|---|---|---|
| I2C1 SCL / SDA (RTC DS3231) | PB6 / PB7 | I2C4: PF14 (CN9-19) / PF15 (CN9-21), AF4 | Nhường PB6 cho FDCAN2_TX |
| USART2 TX / RX (khoảng cách) | PA2 / PA3 | PD5 (CN9-6) / PD6 (CN9-4), AF7 | PA2 là RMII_MDIO |
| OUT_VALVE_MONITOR2 | PG11 | PE10 (CN10-24) | PG11 là RMII_TX_EN |

- **MFF phải dời I2C1, cả firmware lẫn dây, trước khi cắm J3.** Nếu không, PB6 bị hai bên dùng chung.
- SFF-01, SFF-02 và ATT không phải dời chân nào cho cổng này.
- Giữ nguyên: CAN motor (PB8, PB9), UART4 (PD0, PD1), I2C2 (PB10, PB11).
- Không dùng cho việc khác: PB6, PB12, PC7, PB15, và các chân RMII PA1, PA2, PA7, PB13, PC1, PC4, PC5, PG11, PG13.

## 7. Flash khóa đọc (RDP 1)

Theo kế hoạch fwhub, robot xuất xưởng ở **RDP 1**. Theo RM0399 mục 4.5.3:

- Chỉ cần debugger kết nối, STM32 chặn mọi truy cập flash, kể cả của chính firmware đang chạy. **Robot đang chạy sẽ dừng đột ngột.** Chỉ tắt bật nguồn mới chắc chắn trở lại bình thường.
- Muốn nạp qua SWD phải hạ về RDP 0, và việc đó **xóa toàn bộ flash**: bootloader, firmware, địa chỉ mạng (`0x081C0000`) và khóa robot (`0x081E0000`).

| Robot | Dùng được qua cổng |
|---|---|
| RDP 1 (xuất xưởng) | Chẩn đoán và nạp qua CAN FD. **Máy từ chối SWD** |
| RDP 0 (phát triển) | Chẩn đoán, nạp qua CAN FD, debug và nạp qua SWD |
| RDP 1, hỏng cả bootloader | Không cứu được qua cổng. Dùng Flash Station và ST-LINK, vì phải ghi lại khóa robot |

Đã quyết ngày 2026-12-29, xem [requirements.md](requirements.md) mục 1.4.

**Khi dùng Flash Station:** ngắt nguồn motor, rút máy chẩn đoán, tháo JP1, giữ nguồn ngoài của Nucleo đang bật rồi mới cắm USB vào ST-LINK. Xong thì gắn lại JP1 và kiểm robot khởi động đúng.

Máy vẫn cắm vào robot RDP 1 bình thường. Dây SWD có sẵn trong cổng, nhưng firmware của máy giữ chúng ở trở kháng cao.

## 8. Sử dụng

1. Dừng robot. Ngắt nguồn motor bằng công tắc phần cứng nếu định debug hoặc nạp.
2. Mở nắp, cắm máy, khóa connector. Đèn của máy sáng.
3. Kết nối laptop vào Wi-Fi của máy. **Không cắm USB giữa máy và laptop khi máy đang ở trên robot**, vì USB nối GND của robot với laptop.
4. Xong thì rút máy, chờ 2 giây nếu muốn cắm lại. Đậy nắp.
5. Chỉ bật lại nguồn motor sau khi đã rút máy và robot khởi động đúng.

ESD đã có trên board B cho mọi tín hiệu của cổng. Robot không cần thêm.

## 9. Kiểm trước khi bàn giao

- [ ] Có cầu chì tại converter. Đo cực tính cáp J2.
- [ ] Ngắt nguồn motor: cổng vẫn có 24 V, Nucleo vẫn chạy.
- [ ] Ngắt nguồn motor: STM32 đọc được trạng thái "đã ngắt". Rút dây tín hiệu này: đọc thành "chưa ngắt".
- [ ] Giữ NRST: driver motor vẫn bị khóa.
- [ ] `VIN` không thông với chân nào khác. Vỏ tới GND khoảng 1 MΩ, hoặc ghi lại lý do nếu khung robot đã nối GND.
- [ ] Nucleo chạy bằng HSE, JP1 gắn, còn 3V3.
- [ ] MFF: I2C1 đã dời khỏi PB6.
- [ ] Mức RDP đã ghi vào hồ sơ robot.
- [ ] Đã làm xong [bringup.md](bringup.md).

## 10. Chưa xác minh

- Đường 24 V có còn điện khi nguồn motor đã ngắt, và có dư 0.3 A không.
- Dòng ngắn mạch của converter; converter có cách ly không; khung robot có nối GND không.
- Mức của PC10 khi STM32 reset và phản ứng của driver.
- Nucleo mất nguồn USB khi gắn JP1: suy ra từ schematic, chưa đo.
- Hành vi của STM32 ở RDP 1 khi có tín hiệu trên SWD nhưng chưa kết nối hẳn.
