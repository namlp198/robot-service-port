# Bring-up board B

Làm đúng thứ tự. Bước nào không đạt thì dừng, không sang bước sau. Ghi số đo vào bảng ở cuối. **Chưa bước nào được thử trên phần cứng.**

Cần: nguồn phòng lab 0–48 V có giới hạn dòng, đồng hồ, máy hiện sóng, NUCLEO-H755ZI-Q, cáp MIPI10 10 chân, board A đã qua bring-up của nó tới hết mục 6, tải khoảng 0.25 A ở 24 V, và firmware thử cho FDCAN2 ([firmware-requirements.md](firmware-requirements.md)).

GND đo ở TP3 hoặc TP4. Test point ở mặt trên, có in tên tín hiệu.

## 1. Kiểm khi chưa cấp điện

Chưa cắm gì vào J1, J2, J3, J4.

1. Nhìn chiều U1, D2, D3, D4, D5, D6. R4 và R5 có lắp, L1 trống, F1 có cầu chì.
2. Không ngắn mạch xuống GND ở `VIN` (TP1) và `+3V3` (TP2).
3. J2 chân 1 tới J1 chân 1: khoảng 0.2 Ω, tức F1 còn tốt.
4. `CANH` (TP10) tới `CANL` (TP11): khoảng 121 Ω.
5. Pad `SHELL` tới GND: khoảng 1 MΩ.
6. Thông mạch từ J4 sang J1:

| Tín hiệu | J4 | J1 | Điện trở |
|---|---|---|---|
| SWDIO | 2 | 8 | 33 Ω |
| SWCLK | 4 | 16 | 33 Ω |
| SWO | 6 | 6 | 33 Ω |
| NRST | 10 | 14 | 100 Ω |
| VTREF | 1 | 12 | 1 kΩ |

7. J1 chân 5 và 13 (UART) không nối vào đâu.

## 2. Đường 24 V, chỉ cắm J2

**Đo cực tính ở đầu cáp J2 trước khi cắm.** Chân 1 là +, chân 2 là GND. F1 không bảo vệ khi đấu ngược ([review.md](review.md)).

| VIN | Giới hạn dòng | Dòng khi J1 trống |
|---|---|---|
| 12 V | 50 mA | khoảng 0.5 mA |
| 9 V | 50 mA | khoảng 0.3 mA |
| 24 V | 50 mA | khoảng 1 mA |
| 48 V | 50 mA | khoảng 2 mA |

1. Bắt đầu ở 12 V. Ở mỗi mức, TP1 bằng điện áp nguồn, D2 sáng (mờ ở 9 V).
2. Ở 24 V, đặt tải 0.25 A vào J1 chân 1 và 9, giới hạn nguồn 0.5 A. Sụt áp từ J2 tới J1 khoảng 60 mV.
3. Tháo cầu chì khỏi đế: D2 tắt, J1 chân 1 mất điện. Lắp lại.

## 3. Nguồn 3.3 V và trạng thái nghỉ, chỉ cắm J3

Rút J2. Cấp 3.3 V vào J3 chân 1, GND chân 2, giới hạn 50 mA. Để hở chân 3, 5, 7, 8.

| Đo | Phải thấy |
|---|---|
| Dòng vào | dưới 1 mA |
| J3 chân 7, `CAN_STB` | 3.3 V: transceiver ở standby |
| `CANH`, `CANL` | gần 0 V |
| J3 chân 8, `PLUG_DET` | 3.3 V |
| J3 chân 8 khi nối J1 chân 10 với GND | khoảng 0.3 V |

Kéo J3 chân 7 xuống GND: `CANH` và `CANL` lên khoảng một nửa 3.3 V.

## 4. Nucleo, bằng ST-LINK

Làm trước khi gắn JP1, vì sau đó ST-LINK không dùng được.

1. Đọc mức RDP. Phải là **RDP 0**. Ở RDP 1, bước 5 không làm được ([robot-service-port.md](robot-service-port.md) mục 7).
2. Chuyển HSE sang thạch anh X2: hàn X2 25 MHz và C74, C76, đổi cầu hàn theo [robot-service-port.md](robot-service-port.md) mục 6.3. Nạp firmware dùng HSE và xác nhận PLL khóa bằng HSE.
3. Đo clock: đưa SYSCLK chia nhỏ ra một chân MCO và đo bằng máy đếm tần. Sai số dưới 0.01 %.
4. Tắt nguồn. Chuyển Nucleo sang nguồn ngoài (JP2). Gắn JP1. Cấp nguồn, đo 3V3: **phải còn khi JP1 đang gắn**.

## 5. SWD qua board B

Tắt nguồn, nối J4 → CN5 và J3 → Nucleo theo [robot-service-port.md](robot-service-port.md) mục 6. Trước khi cắm cáp J4, đo thông mạch: chân 1 tới chân 1, đủ 10 dây.

1. Cấp nguồn. Nucleo không bị reset. TP9 (`VTREF`) là 3.3 V.
2. Cắm board A vào J1 bằng dây và cáp thật. TP9 khoảng 3.2 V. Nucleo không bị reset lúc cắm và rút, thử 20 lần.
3. CAN chưa chạy nên máy không đọc được mức RDP: xác nhận riêng trên máy rằng đây là board phát triển (PR-05). Chỉ làm khi đã đo RDP 0 ở mục 4 bước 1.
4. Kết nối SWD ở **1 MHz**. Đọc IDCODE, dừng và chạy **CM7**, đọc RAM, rồi **CM4**.
5. Tăng lên 4 MHz. 10 MHz không bảo đảm với chiều dài dây này.
6. SWO: chuỗi đã biết trong 5 phút, không mất ký tự.
7. **Nạp lặp 50 lần**, mỗi lần đọc lại so sánh và kiểm target có chạy. Yêu cầu 50/50.
8. NRST: board A giữ reset từ 1 ms trở lên. Đo TP8: mức thấp dưới 0.1 V.

UART: cổng này không có, vì J1 chân 5 và 13 để trống. Chỉ thử UART trên board A theo bring-up của nó.

Xem SWCLK và SWDIO ở đầu STM32 bằng máy hiện sóng: không có gai cắt ngưỡng trên cạnh.

## 6. CAN FD

1. Tắt nguồn, đo `CANH`–`CANL` khi hai board đã nối: khoảng 60 Ω. Nếu 120 Ω, jumper kết thúc của board A đang hở.
2. **Giữ NRST của Nucleo:** J3 chân 7 vẫn 3.3 V, bus im lặng.
3. 500 kbit/s, khung classic 8 byte: 10 000 khung mỗi chiều, bộ đếm lỗi bằng 0.
4. 500 kbit/s / 2 Mbit/s có BRS, **khung 64 byte**: 100 000 khung mỗi chiều, bộ đếm lỗi bằng 0.
5. Đọc `FDCAN_PSR.TDCV`: khoảng 31 hoặc thấp hơn. Lớn hơn nhiều thì kiểm lại TDC.
6. Đo 3V3 tại TP2 khi phát liên tục: từ 3.0 V trở lên.
7. **Bus motor:** chạy FDCAN1 cùng lúc với bước 4. Bộ đếm lỗi của FDCAN1 bằng 0. Sau đó tắt FDCAN2 bằng firmware: FDCAN1 vẫn chạy.
8. Chập `CANH` với `CANL` 10 giây rồi nhả: robot không reset, 3V3 không sụt, FDCAN2 tự hoạt động lại.

## 7. Nguồn cho cả hai board và cắm nóng

Nối J2 vào nguồn lab, board A cắm ở J1. Thử lần lượt từng mức. Board A chạy Wi-Fi và gửi CAN trong 5 phút.

| VIN | Giới hạn dòng | Dòng đo được, không quá |
|---|---|---|
| 9 V | 1.0 A | 0.68 A |
| 12 V | 0.8 A | 0.50 A |
| 24 V | 0.5 A | 0.25 A |
| 48 V | 0.3 A | 0.13 A |

Sau đó thử cắm nóng:

1. Đặt 24 V, giới hạn 0.5 A. Cắm và rút board A 20 lần, mỗi lần chờ 5 giây.
2. Nucleo không reset, F1 không đứt. Đỉnh ở TP1 dưới 100 V, mức chịu của board A; dự kiến không quá khoảng 50 V.
3. Lặp lại khi FDCAN1 đang chạy.

## 8. Lắp vào robot

Chỉ làm khi mọi bước trên đạt.

1. **Ngắt nguồn motor bằng phần cứng**, kê robot. Board B không phải thiết bị an toàn.
2. Kiểm có cầu chì trên dây + tại converter.
3. Đo cáp J2 trước khi cắm: khoảng 24 V, đúng cực, **còn điện khi nguồn motor đã ngắt**.
4. Kiểm từng dây từ ổ PT tới J1 theo [robot-service-port.md](robot-service-port.md) mục 5. Từ `VIN` tới mọi chân khác không thông.
5. Làm checklist bàn giao ở mục 9 của tài liệu đó.
6. Trong robot, lặp lại mục 5 bước 1, 2 và mục 6 bước 4. Robot RDP 0: thêm mục 5 bước 4. Robot RDP 1: thử mở SWD, máy phải **từ chối** và robot vẫn chạy. Chạy động cơ khi thử CAN chỉ khi robot đã kê chắc và có người ở nút dừng.

## 9. Bảng ghi

| Mục | Số đo | Đạt | Ngày, người đo |
|---|---|---|---|
| Điện trở `CANH`–`CANL`: riêng board B / đã nối board A | | | |
| 9 / 12 / 24 / 48 V: dòng, LED | | | |
| Sụt áp J2 → J1 ở 0.25 A | | | |
| 3.3 V: dòng standby, `CAN_STB`, `PLUG_DET` | | | |
| HSE: tần số đo được | | | |
| 3V3 của Nucleo khi gắn JP1 | | | |
| `VTREF`: chưa cắm / đã cắm board A | | | |
| Cắm rút không reset | /20 | | |
| SWD: CM7 / CM4 / tần số | | | |
| Nạp lặp | /50 | | |
| CAN FD 64 byte: số khung / số lỗi | | | |
| FDCAN1 khi FDCAN2 chạy, khi FDCAN2 tắt | | | |
| Đỉnh TP1 khi cắm nóng | | | |
| Trong robot: 24 V khi motor đã ngắt | | | |
