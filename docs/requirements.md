# Yêu cầu và các điểm mâu thuẫn, board B

Nguồn: đề bài `esp32-swd-probe-kicad-prompt.md` mục 2.8, các quyết định đã duyệt của board A. Công cụ: KiCad 10.0.7 và `kicad-cli`, không có KiCad MCP.

Đã duyệt: header SWD **MIPI10**, PCB **4 lớp** (Cổng 1); board **60 × 45 mm**, 4 lỗ M3, giữ các giả định ở mục 4 (Cổng 2).

## 1. Điểm mâu thuẫn và cách xử lý

### 1.1 CN5 của Nucleo có 10 chân, không phải 14

Đề bài yêu cầu header STDC14 nối cáp tới CN5. Tài liệu của ST cho thấy:

- Schematic MB1363 D-01 (H755ZIQ) trang 9 ghi CN5 là "MIPI10 on STDC14 footprint".
- UM2408 Rev 6 bảng 4 gọi CN5 là "MIPI-10 debug connector". Ảnh trang 1 (board MB1363B) thấy 10 chân mạ vàng, nhãn "MIPI10".

Bốn vị trí ngoài cùng của STDC14 (1, 2, 13, 14) chỉ có pad. Cáp 14 chân có cắm được hay không thì **chưa xác minh**, phải nhìn board thật.

| | A. MIPI10 (**đã chọn**) | B. STDC14 như đề bài |
|---|---|---|
| Header trên board B | FTSH-105-01-L-DV-K, 10 chân | FTSH-107-01-L-DV-K, 14 chân |
| Cáp tới CN5 | FFSD-05, 10 chân, hai đầu giống nhau | Cáp chuyển STDC14 → MIPI10 (có trong bộ STLINK-V3SET) |
| Tín hiệu | Đủ SWDIO, SWCLK, SWO, NRST, VTREF, GND | Như A |
| UART 13, 14 | Không có; đề bài cũng cấm nối | Để hở |

Phương án A không mất tín hiệu nào vì chân MIPI10 1–10 chính là STDC14 3–12.

**Ảnh hưởng tới board A:** cắm board A thẳng vào CN5 cũng cần cáp STDC14 → MIPI10, và UART (13, 14) không đi qua được. `bringup.md` của board A đang ghi "cắm cáp STDC14 vào CN5", cần sửa.

### 1.2 CAN_STB và PLUG_DET

Đã đổi ở Cổng 1 của board A: CAN_STB = **PC7**, PLUG_DET = **PB15** (đề bài ghi PD14, PD15, đang là đèn và còi trên SFF, ATT). Kiểm lại hôm nay, commit của cả ba repo không đổi (`robot_s_rtos` 4df0095, `robot_att` 8e517ef, `robot_stm_base` 79bed3c): PB12, PB15, PC7 không có trong `.ioc` nào, trên mọi nhánh.

PB6 vẫn là I2C1_SCL trên các nhánh MFF, và trên nhánh cũ `feature_log_sff` (47c5405). Phải dời I2C1 sang I2C4 trước khi dùng board B trên MFF.

### 1.3 Nối vào Nucleo

| Tín hiệu | STM32 | Morpho CN12 | Zio |
|---|---|---|---|
| FDCAN2_RX | PB12 | 16 | CN7-7 |
| FDCAN2_TX | PB6 | 17 | CN10-14 |
| CAN_STB | PC7 | 19 | CN7-11 |
| PLUG_DET | PB15 | 26 | CN7-3 |
| GND | - | 9, 20 | CN7-8, CN8-11 |
| 3V3 | - | không có; CN11-16 | CN8-7 |

Nguồn: UM2408 bảng 19, MB1363 D-01 trang 5.

- CN11 và CN12 **không gắn sẵn header**, chỉ có lỗ. Hàn header hoặc hàn dây.
- Zio có sẵn ổ cái, nhưng dây cắm rời dễ tuột khi robot rung. Chỉ nên dùng để thử.
- **SB11:** UM2408 nói phải gỡ mới dùng được PB6 trên morpho. Theo schematic, SB11 chỉ nối PB6 ra CN10-14, SB15 mặc định hở. Vậy dùng CN12 thì để SB11 cũng được, miễn không cắm gì vào CN10-14. Dùng CN10-14 thì **phải giữ** SB11.
- STM32 cần chạy bằng thạch anh ngoài (X2, chưa gắn sẵn) thì CAN FD mới đủ chính xác. Xem tài liệu board A mục 1.3.

### 1.4 Robot xuất xưởng khóa đọc flash (RDP 1)

Brief muốn cứu robot qua SWD. Theo kế hoạch fwhub, robot xuất xưởng ở RDP 1. Khi đó debugger kết nối làm robot dừng, và nạp qua SWD phải xóa toàn bộ flash, gồm cả khóa robot.

**Quyết định, 2026-12-29:**

- Robot ở RDP 1 chỉ được chẩn đoán và nạp qua **CAN FD**.
- **Máy chẩn đoán từ chối SWD khi robot ở RDP 1.** Không có cách bỏ qua.
- Khi bootloader hỏng, cứu robot bằng **Flash Station** và ST-LINK, vì Flash Station ghi lại được khóa robot.
- SWD qua cổng dịch vụ chỉ dùng cho robot phát triển ở RDP 0.

Không đổi schematic hay board. Chi tiết: [robot-service-port.md](robot-service-port.md) mục 7, [firmware-requirements.md](firmware-requirements.md) mục 3.2.

## 2. Yêu cầu và cách đáp ứng

| Yêu cầu của đề bài | Cách làm |
|---|---|
| Connector cặp với J1 của board A | PT02E-14-19S trên vỏ robot (tiếp điểm cái), dây ngắn vào header Micro-Fit 2×8. Cùng bảng chữ PT và số chân với board A |
| Transceiver CAN FD riêng, 3.3 V, từ 5 Mbit/s | TCAN3413DR, 8 Mbit/s, giống board A |
| 120 Ω cố định | 2 × 60.4 Ω và 4.7 nF ở điểm giữa, không có jumper |
| ESD | ESD2CANFD24 cho CAN, 2 × TPD4E05U06 cho 6 tín hiệu, SMCJ60CA cho VIN |
| 3V3 từ nguồn logic của robot | Lấy từ 3V3 của Nucleo, tối đa 130 mA |
| Header FDCAN2_TX, RX, CAN_STB, 3V3, GND | Thêm PLUG_DET vào cùng header, 8 chân |
| Không nối UART | J1 chân 5 và 13 để trống |
| VIN 24 V, cầu chì 1 A, đèn báo | Cầu chì có đế thay được, LED sau cầu chì |
| PLUG_DET: pull-up 3V3 và ESD | 10 kΩ, 1 kΩ nối tiếp, 100 nF |

Header STM32 (JST XA): 1 = 3V3, 2 = GND, 3 = FDCAN2_TX, 4 = GND, 5 = FDCAN2_RX, 6 = GND, 7 = CAN_STB, 8 = PLUG_DET.

## 3. Phần thêm ngoài đề bài

- **CAN_STB kéo lên 10 kΩ:** STM32 đang reset hoặc chưa nạp firmware thì transceiver ở standby, không làm nhiễu bus.
- **VTREF qua 1 kΩ:** chập ở cổng chỉ lấy 3.3 mA, không kéo sập 3V3 của robot. Board A vẫn đo đúng (3.22 V).
- **NRST kéo lên 10 kΩ về VTREF của Nucleo**, thêm 100 Ω nối tiếp. Chân NRST lộ ra ngoài vỏ, nước hoặc bụi dẫn điện có thể giữ robot ở reset. Ngưỡng điện trở rò giảm từ 21 kΩ xuống 3.6 kΩ. Không kéo về 3V3 của header STM32, vì đứt dây đó sẽ kéo NRST xuống.
- **33 Ω nối tiếp** trên SWDIO, SWCLK, SWO: giảm phản xạ của dây và hạn dòng khi chạm chập ở cổng. Thêm ở giai đoạn schematic.
- **SHELL:** 1 MΩ song song 4.7 nF 1 kV về GND, như board A.
- **Cầu chì ở đầu converter (bắt buộc, phía robot):** F1 không bảo vệ khi dây J2 bị đấu ngược, vì dòng chảy về qua GND của Nucleo. Phải có cầu chì trên dây + ngay tại converter, và đo cực tính ở đầu cáp J2 trước khi cắm lần đầu.
- **Nắp che** cho ổ PT khi không dùng. Nên coi là bắt buộc.

Không thêm: bus switch ngắt SWD và NRST khi chưa cắm máy. Nó bảo vệ tốt hơn khi cổng bị ướt, nhưng thêm IC trên đường SWD và một điểm hỏng. Thêm được nếu muốn.

## 4. Câu hỏi còn mở

| # | Câu hỏi | Nếu chưa có câu trả lời |
|---|---|---|
| 2 | Robot hiện nối dây vào Nucleo thế nào: board đế, header hàn thêm hay ổ Zio? | Board B dùng dây rời ra CN12 |
| 3 | Đường 24 V có **còn điện khi công suất motor đã ngắt** không? | Ghi thành yêu cầu cho robot. Nếu không, máy tắt đúng lúc cần chẩn đoán |
| 4 | Bộ 24 V: còn dư 0.3 A không, có cách ly không, dòng ngắn mạch có dưới 50 A không? ATT và MFF có cùng loại không? | Giả định có, không cách ly, dưới 50 A |
| 5 | Vỏ robot có nối với GND ở chỗ khác không? | Giữ mạch RC ở mục 3 |
| 6 | Vị trí lắp trong robot | Mặt trên hướng ra ngoài để cắm dây và đo; dây board B → ổ PT tối đa 15 cm |

## 5. Chuyển sang giai đoạn sau

Đã viết: [hướng dẫn lắp vào robot](robot-service-port.md), [bring-up](bringup.md), [yêu cầu bootloader CAN FD](can-fd-bootloader-requirements.md), [yêu cầu firmware](firmware-requirements.md).

Còn một mâu thuẫn chưa quyết: brief yêu cầu ngắt nguồn motor bằng phần cứng trước khi debug hoặc nạp. Robot hiện chưa có cách ngắt này.
