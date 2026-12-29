# Yêu cầu firmware

Chỉ là yêu cầu, chưa có code. Gồm firmware ứng dụng của robot (STM32H755) và firmware của máy chẩn đoán (board A, ESP32-S3). Bootloader robot có tài liệu riêng: [can-fd-bootloader-requirements.md](can-fd-bootloader-requirements.md).

"Phải" là bắt buộc, "nên" là khuyến nghị. Code robot đã đối chiếu: `robot_s_rtos` 4df0095, `robot_att` 8e517ef, `robot_stm_base` 79bed3c.

## 1. Nguyên tắc chung

| Chế độ | Khi nào dùng được |
|---|---|
| Chẩn đoán: đọc trạng thái, đọc lỗi | Luôn luôn, kể cả khi robot đang chạy |
| Xóa lỗi | Khi robot đứng yên |
| Nạp qua CAN FD | Sau khi nhấn nút ARM trên máy **và** nguồn motor đã ngắt |
| Debug, nạp qua SWD | Sau khi nhấn nút ARM, nguồn motor đã ngắt, **và** robot ở RDP 0. RDP 1: luôn từ chối |

Máy và cổng dịch vụ **không phải chức năng an toàn**. Không có lệnh nào qua cổng này được làm robot chuyển động, bật van hoặc nhả khóa driver.

## 2. Firmware robot

### 2.1 Clock

- **RB-01** Chuyển nguồn PLL từ HSI sang HSE 25 MHz (thạch anh X2). Nguồn PLL dùng chung cho cả ba bộ, nên **PLL2 của ADC cũng phải tính lại**.

| | Hiện nay, HSI 64 MHz | Mới, HSE 25 MHz | Kết quả, không đổi |
|---|---|---|---|
| PLL1 M / N / P / Q | 4 / 25 / 2 / 8, `VCIRANGE_3` | **2 / 32 / 2 / 8**, `VCIRANGE_3` | 200 MHz; FDCAN 50 MHz |
| PLL2 M / N / P | 4 / 10 / 2, `VCIRANGE_3` | **5 / 32 / 2**, `VCIRANGE_2` | 80 MHz |

- **RB-02** Vì clock FDCAN vẫn là 50 MHz, bit timing của CAN motor không đổi.
- **RB-03** HSE không khởi động: chạy tiếp bằng HSI, báo lỗi, **không bật FDCAN2**. Không để robot đứng ở `Error_Handler` vì thiếu thạch anh.

### 2.2 FDCAN2

- **RB-10** Chân: PB6 = TX, PB12 = RX (AF9), PC7 = `CAN_STB`, PB15 = `PLUG_DET` (vào, không cần pull trong). Giống nhau ở mọi model, đặt trong phần `.ioc` chung.
- **RB-11** Chế độ FD có BRS, bật gửi lại tự động, tắt lọc cạnh. Bit timing như bootloader mục 7. FDCAN1 giữ classic.
- **RB-12** FDCAN1 và FDCAN2 dùng chung 2560 word Message RAM, phần cứng **không** phát hiện chồng vùng (RM0399 mục 59.4.3).

| | Offset | Cấu hình | Số word |
|---|---|---|---|
| FDCAN1, SFF và ATT | 0 | 1 filter, 1 Rx, 8 Tx, 8 byte | 37 |
| FDCAN2 | **128** | 2 filter, 32 Rx, 16 Tx, 64 byte | 866, tới word 994 |

- **RB-13** Kiểm lúc biên dịch hoặc khởi động rằng hai vùng không chồng nhau.
- **RB-14** **Tắt FDCAN2 không được gọi `__HAL_RCC_FDCAN_CLK_DISABLE()`.** Clock này chung cho cả hai bộ; `HAL_FDCAN_MspDeInit()` hiện gọi nó, nên nếu chép cho FDCAN2 thì rút máy sẽ làm chết CAN motor.
- **RB-15** Trên MFF: `MX_FDCAN1_Init` dùng filter extended nhưng `ExtFiltersNbr = 0`, làm ghi đè vùng Rx FIFO0. Phải sửa trước khi thêm FDCAN2.
- **RB-16** Mặc định: đặt `CAN_STB` mức cao **trước** khi đổi chân sang ngõ ra.
- **RB-17** Cắm máy: `PLUG_DET` thấp liên tục 50 ms → `CAN_STB` thấp → chờ ít nhất 30 µs → bật FDCAN2.
- **RB-18** Rút máy, `PLUG_DET` cao 50 ms: hủy phiên, dừng FDCAN2, `CAN_STB` cao.
- **RB-19** Bus-off hoặc bus bị chập: tự khởi động lại sau 1 giây, không giới hạn số lần, không ảnh hưởng phần còn lại.

### 2.3 Task và an toàn

- **RB-20** Task dịch vụ có ưu tiên **thấp hơn** task LoRa, motor và failsafe. Không làm task nào khác trễ watchdog.
- **RB-21** Cắm hoặc rút máy không được làm đổi trạng thái motor, van, đèn, còi.
- **RB-22** Vào bootloader chỉ khi: đã xác thực, robot đứng yên, nguồn motor đã ngắt. Trình tự: dừng motor, khóa driver, ghi từ yêu cầu vào RTC backup, reset toàn hệ thống.
- **RB-23** Ứng dụng phải báo "khởi động xong" sau 10 giây chạy ổn định, để bootloader xóa bộ đếm lỗi.
- **RB-24** ATT hiện **chưa có watchdog**: khi lỗi nặng, MCU đứng tại chỗ tới khi tắt nguồn. Phải thêm, nếu không bootloader không tự cứu được.
- **RB-25** Đọc tín hiệu nguồn motor đã ngắt từ phần cứng, đứt dây hiểu là chưa ngắt. Chân chưa chọn.
- **RB-26** Nếu dùng WWDG thì phải đặt phạm vi reset toàn hệ thống (`WW1RSC`, `WW2RSC`), theo errata ES0445.

### 2.4 Dữ liệu chẩn đoán

- **RB-30** Trả được ít nhất các mục dưới. Mức RDP phải đọc được **không cần xác thực**, vì máy cần nó để từ chối SWD:
  - Phiên bản, commit, `product_id`, `model_id` của cả hai lõi, lấy từ `g_fw_info`.
  - Mã chip, **mức RDP**, nguồn clock đang dùng, lý do reset lần trước.
  - Trạng thái nguồn motor, mức PC10, trạng thái dừng khẩn.
  - Nội dung `g_app_diag`: thời gian chạy, stack, heap, lỗi nghiêm trọng gần nhất.
  - Bộ đếm lỗi của FDCAN1 và FDCAN2, điện áp pin, cảm biến.
- **RB-31** Lỗi được lưu qua mất điện, có mã, thời điểm, số lần. Chỗ lưu chưa chọn: hai sector cuối bank 2 đã có chủ.
- **RB-32** Không trả ra khóa robot dưới bất kỳ hình thức nào. Không có lệnh đọc bộ nhớ tùy ý.
- **RB-33** Log đi qua SWO (PB3) hoặc CAN FD, **không** qua USART3 vì LoRa đang dùng.

## 3. Firmware máy chẩn đoán

### 3.1 Nền

Farpatch, cấu hình "Custom PCB", lo phần SWD, SWO, UART và Wi-Fi. **Phải viết thêm:** CAN FD, nút ARM, đọc lỗi, nạp qua CAN. Repo Farpatch không có file giấy phép; phần lõi Black Magic Debug ghi **GPL v3 trở lên** trong header. Phải kiểm nghĩa vụ công bố mã nguồn trước khi giao máy ra ngoài công ty.

| Chức năng | GPIO |
|---|---|
| SWDIO / SWCLK / SWO / NRST | 11 / 12 / 9 / 13; hai chân direction đặt −1 |
| UART TX / RX | 17 / 18 |
| CAN SPI: SCK / MOSI / MISO / CS / INT | 4 / 5 / 15 / 16 / 2 |
| `CAN_STB` | **38**, mức cao là standby |
| Nút ARM / `VTREF_ADC` / `BUS_EN_STAT` | 6 / 1 / 8 |
| Đèn trạng thái, kết nối, ARMED | 21 (xanh), 47 (vàng), 48 (đỏ) |

### 3.2 An toàn và nút ARM

- **PR-01** Nạp và debug bị khóa cho tới khi **nhấn giữ nút ARM thật 2 giây**. Không có lệnh Wi-Fi nào thay được nút này.
- **PR-02** Tự khóa lại sau **10 phút** không hoạt động, khi rút máy, khi mất Wi-Fi quá 30 giây, và khi khởi động lại. Không khóa giữa lúc đang ghi flash.
- **PR-03** Đèn đỏ sáng suốt thời gian ARMED.
- **PR-04** Khi chưa ARMED: SWDIO, SWCLK ở trở kháng cao, NRST nhả. **Không tự dò SWD** lúc khởi động hay khi cắm máy. Phần cứng không chặn thay: bus switch tự nối khi `VTREF` hợp lệ.
- **PR-05** Trước khi mở SWD: đọc mức RDP và trạng thái nguồn motor qua CAN, từ ứng dụng hoặc bootloader. Xử lý theo mức RDP:

| Mức RDP đọc được | Máy phải làm |
|---|---|
| RDP 0 | Cho mở SWD khi đủ điều kiện ARM và nguồn motor đã ngắt |
| **RDP 1** | **Từ chối, không phát xung nào lên SWD.** Không có cách bỏ qua, kể cả khi đã ARMED. Báo: dùng CAN FD, hoặc Flash Station nếu bootloader hỏng |
| Không đọc được | Mặc định từ chối. Chỉ mở khi người dùng xác nhận riêng, cho từng lần cắm, rằng đây là board phát triển chưa khóa flash |

- **PR-06** Không cung cấp lệnh hạ RDP hoặc xóa toàn chip. Lệnh này xóa cả khóa robot. Việc đó dành cho Flash Station.
- **PR-07** Giao diện luôn hiện: `DISABLE MOTOR POWER BEFORE DEBUG` khi ARMED.
- **PR-08** Khi mở SWD theo dòng "Không đọc được": việc đầu tiên sau khi kết nối là đọc mức RDP từ `FLASH_OPTSR_CUR`. Nếu là RDP 1 thì ngắt SWD ngay và báo phải **tắt bật nguồn robot**. Khả năng đọc thanh ghi này qua SWD ở RDP 1: `CHƯA XÁC MINH`; đọc không được cũng xử lý như RDP 1.
- **PR-09** Áp dụng cho mọi đường vào SWD: giao diện web, GDB, nạp file, tự dò target. Kiểm trong lớp điều khiển SWD, không chỉ ở giao diện.

### 3.3 SWD, NRST

- **PR-10** Phải định nghĩa `CONFIG_RESET_PUSHPULL`. Macro này không có trong Kconfig của Farpatch, phải thêm. Thiếu nó, **robot bị giữ ở reset**.
- **PR-11** Bắt đầu ở 1 MHz, tối đa 4 MHz khi qua J1.
- **PR-12** Giữ reset từ 1 ms trở lên; sau khi nhả chờ ít nhất 2 ms.
- **PR-13** Theo dõi `BUS_EN_STAT`: khi bus ngắt giữa chừng thì hủy thao tác và báo lỗi rõ.
- **PR-14** Qua board B không có UART (J1 chân 5, 13 để trống). Giao diện không được hiện UART là đang dùng được.

### 3.4 CAN FD

- **PR-20** Dùng MCP2518FD, SPI 16 MHz, không quá 17 MHz. Không dùng TWAI của ESP32-S3.
- **PR-21** Clock 40 MHz: nominal 1 / 63 / 16, data 1 / 15 / 4 (prescaler / Seg1 / Seg2), `TDCO` 16. Khớp với FDCAN2.
- **PR-22** GPIO38 lên cao sớm nhất có thể khi khởi động, trước `esp_restart()`, và có watchdog reset cấp lõi trở lên. Chi tiết: `docs/review.md` của board A.
- **PR-23** Chỉ gửi khi người dùng yêu cầu hoặc để giữ phiên. Kiểm thạch anh Y1 đã chạy trước khi bật bus.
- **PR-24** Nạp: kiểm chữ ký, model và phiên bản của file ở máy trước khi gửi; bootloader vẫn kiểm lại độc lập. Mất Wi-Fi giữa chừng không được làm hỏng việc nạp: chép đủ file vào máy trước khi bắt đầu xóa.
- **PR-25** Ghi nhật ký mỗi lần nạp: robot, phiên bản trước và sau, thời gian, kết quả.

### 3.5 Wi-Fi

- **PR-30** Máy tự phát Wi-Fi. Mỗi máy có SSID và **mật khẩu riêng**, ngẫu nhiên, từ 12 ký tự, in trên nhãn. Không có mật khẩu mặc định chung.
- **PR-31** WPA2 trở lên. Tối đa một người điều khiển cùng lúc; người khác chỉ xem.
- **PR-32** Cập nhật firmware của máy phải có chữ ký, giữ được bản cũ để quay lui.
- **PR-33** Khi có VIN và USB cùng lúc: hiện cảnh báo rút USB, vì USB nối GND robot với laptop.

## 4. Firmware thử cho bring-up

Cần trước khi làm [bringup.md](bringup.md):

1. **Robot:** cấu hình mục 2.1 và 2.2, gửi trả lại khung nhận được, đếm lỗi, đọc `PSR.TDCV`, điều khiển `CAN_STB`, chuỗi đếm qua SWO.
2. **Máy:** gửi và kiểm khung classic 8 byte và FD 64 byte, đếm lỗi.

## 5. Nghiệm thu

| # | Phép thử | Đạt khi |
|---|---|---|
| 1 | Robot chạy bình thường, cắm rút máy 50 lần | Không reset, không đổi trạng thái motor, FDCAN1 không có lỗi mới |
| 2 | Đọc dữ liệu liên tục 1 giờ khi robot chạy trên giá | Không trễ watchdog, chu kỳ task motor không đổi |
| 3 | Rút máy, FDCAN2 tắt | CAN motor vẫn chạy (RB-14) |
| 4 | Chập `CANH`–`CANL` 10 giây | Tự phục hồi, robot không bị ảnh hưởng |
| 5 | Bỏ thạch anh X2 | Robot vẫn chạy, FDCAN2 tắt, có báo lỗi |
| 6 | Gửi lệnh nạp khi chưa nhấn ARM; khi nguồn motor còn | Bị từ chối ở cả hai phía |
| 7 | Cắm máy, chưa nhấn ARM, đo SWCLK và SWDIO | Không có xung |
| 8 | Robot RDP 1, đã ARMED, thử mở SWD qua web và GDB | Máy từ chối, không có xung trên SWCLK và SWDIO, robot vẫn chạy |
| 8b | Rút CAN hoặc robot không trả lời, thử mở SWD | Bị từ chối cho tới khi xác nhận riêng; rút cắm lại thì phải xác nhận lại |
| 9 | ESP32 khởi động lại, panic, treo | `CAN_STB` của máy lên cao, bus không bị giữ |
| 10 | Để máy ARMED 10 phút | Tự khóa, đèn đỏ tắt |

## 6. Cần quyết định

Các con số 2 giây, 10 phút, 50 ms, 1 giây, 10 giây là **đề xuất**.

1. Chân đọc tín hiệu nguồn motor đã ngắt.
2. Chỗ lưu mã lỗi qua mất điện.
3. Giao thức và cách xác thực: xem tài liệu bootloader mục 12.
4. MFF có chuyển sang cùng repo theo model không. Nếu có, PC10, PF15, PE0, PG10, PC0 phải cấu hình theo model.
