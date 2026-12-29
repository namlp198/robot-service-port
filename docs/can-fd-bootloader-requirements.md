# Yêu cầu bootloader CAN FD

Chỉ là yêu cầu, chưa có code. Target: STM32H755ZI trên NUCLEO-H755ZI-Q, qua board B. "Phải" là bắt buộc, "nên" là khuyến nghị. Mục ghi **đề xuất** cần người duyệt chọn.

Nguồn: RM0399 Rev 5, datasheet DS12919 Rev 3, AN2606 Rev 71, UM2408 Rev 6, errata [ES0445 Rev 7](https://www.st.com/resource/en/errata_sheet/es0445-stm32h745xig-stm32h755xi-stm32h747xig-stm32h757xi-device-errata-stmicroelectronics.pdf); code robot ở commit `robot_s_rtos` 4df0095, `robot_att` 8e517ef, `robot_stm_base` 79bed3c. Các số tính toán: `checks/calc.py` mục 6, 11, 12, 13.

## 1. Vì sao cần bootloader riêng

- Bootloader có sẵn trong ROM chỉ nhận FDCAN ở PH13 và PH14 (AN2606 bảng 145). Gói LQFP144 trên Nucleo không có hai chân này (datasheet hình 6).
- Robot xuất xưởng ở RDP 1. Nạp qua SWD buộc phải xóa toàn bộ flash, mất cả khóa robot. Bootloader trong flash ghi được firmware mới mà **không phải hạ RDP** (RM0399 mục 4.5.3: ở mức 1, khi không có debugger, mọi thao tác đọc, ghi, xóa của chương trình đều được phép).

Bootloader được nạp lần đầu qua SWD, bằng Flash Station và trước khi bật RDP 1.

Đã quyết: với robot RDP 1, CAN FD là đường nạp **duy nhất** qua cổng dịch vụ ([requirements.md](requirements.md) mục 1.4). Bootloader hỏng thì phải mở robot và dùng Flash Station, nên BL-02 và mục 5 là yêu cầu quan trọng nhất của tài liệu này.

## 2. Phân vùng flash

Flash có hai bank, mỗi bank 8 sector 128 KB. Đơn vị xóa nhỏ nhất là một sector, đơn vị ghi là 32 byte.

| Địa chỉ | Kích thước | Nội dung | Hiện nay |
|---|---|---|---|
| `0x08000000` | 128 KB | **Bootloader** | Ứng dụng CM7 |
| `0x08020000` | 896 KB | Ứng dụng CM7 | Ứng dụng CM7, từ `0x08000000`, 1 MB |
| `0x08100000` | 768 KB | Ứng dụng CM4 | Giữ nguyên |
| `0x081C0000` | 128 KB | Bản ghi địa chỉ mạng | Giữ nguyên |
| `0x081E0000` | 128 KB | Khóa robot | Giữ nguyên |

- **BL-01** Bootloader phải từ chối mọi lệnh xóa hoặc ghi ngoài hai vùng ứng dụng. Kiểm địa chỉ và độ dài trước khi xóa sector đầu tiên.
- **BL-02** Sector bootloader phải được bật chống ghi (WRP). Bootloader và ứng dụng không bao giờ tự đổi option byte.
- **BL-03** Không dùng tính năng đổi bank (`SWAP_BANK`). Đổi bank sẽ dời địa chỉ của bootloader, bản ghi mạng và khóa robot.
- **BL-04** Không giữ bản firmware cũ để quay lui: flash không đủ chỗ cho hai bộ ảnh ở kích thước tối đa. Nạp hỏng thì ở lại bootloader và nạp lại.
- MFF hiện cho CM4 dùng cả 1 MB. Phải đổi linker về 768 KB trước.

Chưa đo được kích thước firmware hiện tại vì trên máy không có bản build. Phải kiểm ảnh CM7 vừa 896 KB trước khi chốt.

## 3. Khởi động

Option byte: `BCM7 = 1`, **`BCM4 = 0`**, `BOOT_CM7_ADD0 = 0x0800`, `BOOT_CM4_ADD0 = 0x0810`. Khi `BCM4 = 0`, CM4 bị giữ cho tới khi CM7 đặt bit `BOOT_C2` trong `RCC_GCR` (RM0399 bảng 58).

- **BL-10** Việc đầu tiên sau reset: đưa mọi ngõ ra của robot về trạng thái an toàn theo model. Trên SFF và ATT: PC10 mức cao (khóa driver); van, đèn, còi tắt. Trên MFF, PC10 là SPI3_SCK, **không** được lái như chân khóa driver.
- **BL-11** `CAN_STB` (PC7) phải ở mức cao trước khi được đặt làm ngõ ra.
- **BL-12** Ở lại bootloader khi có một trong các điều kiện:

| Điều kiện | Ghi chú |
|---|---|
| Ứng dụng yêu cầu | Ghi một từ nhận dạng vào thanh ghi RTC backup rồi reset. Bootloader xóa từ này ngay khi đọc |
| Ảnh CM7 hoặc CM4 không hợp lệ | Mục 4 |
| Ba lần reset liên tiếp do watchdog mà ứng dụng chưa báo khởi động xong | Bộ đếm trong RTC backup |
| `PLUG_DET` thấp và nhận được yêu cầu vào bootloader trong 200 ms đầu | Cứu robot khi ứng dụng hợp lệ nhưng chạy sai |

- **BL-13** Chỉ cắm máy thì không được giữ robot ở bootloader. Không cắm máy thì thời gian thêm vào khởi động phải dưới 100 ms, không kể thời gian kiểm ảnh.
- **BL-14** Trước khi nhảy: tắt FDCAN2 và ngắt, đưa `CAN_STB` lên cao, trả clock và ngoại vi về trạng thái reset, đặt `VTOR` tới `0x08020000`, đặt `BOOT_C2` để CM4 chạy, rồi mới nhảy. Ứng dụng CM7 chờ CM4 vào STOP, hết thời gian chờ thì vào `Error_Handler`.
- **BL-15** Nên bật IWDG trước khi nhảy, để ứng dụng treo sớm vẫn dẫn về reset.

## 4. Kiểm ảnh

Dùng lại khối `g_fw_info` 64 byte đang có ở offset `0x400` của mỗi lõi, thêm một **khối xác nhận** ở cuối vùng ứng dụng: độ dài, SHA-256, chữ ký, phiên bản, commit.

- **BL-20** Mỗi lần khởi động: kiểm khối `g_fw_info`, khối xác nhận và SHA-256 của cả hai ảnh. STM32H755 có bộ tính SHA-256 bằng phần cứng.
- **BL-21** Khi nạp: kiểm thêm **chữ ký** trước khi ghi khối xác nhận. Đề xuất Ed25519, cùng loại với kế hoạch fwhub. Khóa công khai nằm trong bootloader; khóa bí mật chỉ ở server.
- **BL-22** Kiểm đúng phần cứng bằng **cả `product_id` và `model_id`**. SFF-01 và SFF-02 có cùng `product_id` 1, chỉ khác `model_id`. Mã phần cứng của board nằm trong bootloader, nạp qua SWD.
- **BL-23** Ảnh CM7 và CM4 phải cùng phiên bản và cùng commit.
- **BL-24** Từ chối ảnh có cờ `DIRTY` hoặc `UNOFFICIAL` trên robot RDP 1. Robot phát triển được phép.
- **BL-25** Cho phép nạp bản cũ hơn nhưng phải báo rõ và ghi lại. **Đề xuất**, cần chốt.

## 5. Mất điện giữa lúc nạp

- **BL-30** Thứ tự bắt buộc:
  1. Kiểm quyền, model, địa chỉ, độ dài, nguồn motor.
  2. Xóa sector chứa **khối xác nhận** trước tiên, của cả hai lõi. Từ đây ảnh cũ không còn hợp lệ.
  3. Xóa các sector còn lại, ghi dữ liệu, đọc lại so sánh.
  4. Tính SHA-256 trên flash, kiểm chữ ký.
  5. Ghi khối xác nhận **sau cùng**.
- **BL-31** Mất điện ở bất kỳ thời điểm nào, lần khởi động sau phải vào bootloader và nạp lại được qua CAN, không cần SWD.
- **BL-32** Đọc một ô flash ghi dở có thể gây lỗi ECC hai bit, kéo theo **bus error** (RM0399 mục 4.7.7). Bootloader phải bắt được lỗi này khi kiểm ảnh và coi ảnh là không hợp lệ, không được treo hay reset lặp.
- **BL-33** Không ghi đè một ô 32 byte đã ghi mà chưa xóa sector.

## 6. Nguồn motor

- **BL-40** Phải từ chối xóa và ghi khi chưa có tín hiệu **nguồn motor đã ngắt**, đọc từ phần cứng. Mức của PC10 không phải là bằng chứng.
- **BL-41** Kiểm lại trước mỗi sector. Nếu nguồn motor bật lại giữa lúc nạp: dừng, giữ driver ở trạng thái khóa, báo lỗi. Ảnh dở vẫn là không hợp lệ.
- **BL-42** Bootloader không bao giờ khởi tạo FDCAN1 hay gửi gì lên bus motor.

Robot **chưa có tín hiệu này** ([robot-service-port.md](robot-service-port.md) mục 3). Trước khi có, chỉ được nạp trên bàn hoặc với bản bootloader phát triển, có người xác nhận nguồn motor đã ngắt.

## 7. Clock và CAN

- **BL-50** Nguồn clock phải là HSE từ thạch anh X2 25 MHz. HSI sai số ±1.47 %, vượt giới hạn ±0.78 % của CAN FD. Không dùng MCO 8 MHz từ ST-LINK, vì mất khi gắn JP1.
- **BL-51** Nếu HSE không khởi động: báo lỗi ra đèn, vẫn chạy ứng dụng hợp lệ nếu có, không phát lên bus.
- **BL-52** Clock FDCAN 50 MHz, như hiện nay.

| FDCAN2, chế độ FD có BRS | Prescaler | Seg1 | Seg2 | SJW | Kết quả |
|---|---|---|---|---|---|
| Nominal | 1 | 79 | 20 | 20 | 500 kbit/s, mẫu ở 80 % |
| Data | 1 | 19 | 5 | 5 | 2 Mbit/s, mẫu ở 80 % |

- **BL-53** Bật bù trễ transceiver: `TDCO = 20`, `TDCF = 0`. Tổng trễ tối đa khoảng 31 đơn vị, dưới giới hạn 127 (RM0399 mục 59, trang 2621).
- **BL-54** Trong bootloader chỉ có FDCAN2 dùng Message RAM. Vẫn nên đặt cùng `MessageRAMOffset` với ứng dụng: [firmware-requirements.md](firmware-requirements.md) mục 2.2.
- **BL-55** Đưa `CAN_STB` xuống thấp, chờ ít nhất 30 µs (tMODE tối đa của TCAN3413), rồi mới bật FDCAN2. Khi ở standby, RXD có thể xuống thấp do tín hiệu đánh thức.

## 8. Ghi flash

- **BL-60** Code xóa và ghi, vector ngắt và code nhận CAN phải chạy từ **RAM**. Khi xóa bank 1, CPU không đọc được bank 1, tức chính bootloader, tới 2 giây mỗi sector (ghi song song 64 bit).
  Nhảy vào code trong RAM sau khi khởi động từ flash là được phép. **Khởi động** từ RAM ở RDP 1 thì bị coi là xâm nhập và flash bị khóa (RM0399 mục 4.5.3).
- **BL-61** Watchdog phải được nuôi trong lúc xóa.
- **BL-62** Trong lúc xóa phải trả lời "đang xử lý" đúng hạn, để máy không coi là mất kết nối.
- **BL-63** Có bộ đệm và điều khiển luồng. Ghi flash chậm nhất 394 µs mỗi khung, ngang tốc độ bus 390 µs mỗi khung, nên không có dư.
- **BL-64** Xóa cache sau khi xóa và ghi, trước khi đọc lại so sánh.

Thời gian ước tính cho cả hai ảnh ở kích thước tối đa (1664 KB): xóa 13–26 s, truyền 11 s, chưa tính giao thức. Mục tiêu: **dưới 90 giây**.

## 9. Giao thức

**Đề xuất UDS (ISO 14229) trên ISO-TP (ISO 15765-2)**, khung CAN FD 64 byte. Lý do: có sẵn lệnh đọc lỗi, xóa lỗi, đọc dữ liệu và nạp firmware; dùng chung cho ứng dụng và bootloader; có công cụ thử sẵn. Đổi lại phức tạp hơn giao thức tự làm. Hai tiêu chuẩn này có phí, tôi chưa mở; mã lệnh dưới đây là kiến thức chung, **phải đối chiếu bản chính thức trước khi viết code**.

| Dùng cho | Lệnh | Bootloader | Ứng dụng |
|---|---|---|---|
| Đổi phiên | `0x10` | có | có |
| Reset | `0x11` | có | có, khi robot đứng yên |
| Đọc, xóa lỗi | `0x19`, `0x14` | không | có |
| Đọc dữ liệu | `0x22` | phiên bản, model, trạng thái | có |
| Xác thực | `0x27` hoặc `0x29` | có | có |
| Xóa, kiểm ảnh | `0x31` | có | không |
| Nạp | `0x34`, `0x36`, `0x37` | có | không |
| Giữ phiên | `0x3E` | có | có |

- **BL-70** ID đề xuất: `0x7E0` yêu cầu, `0x7E8` trả lời, 11 bit. Bus chỉ có hai nút.
- **BL-71** **Không có lệnh đọc bộ nhớ tùy ý.** Không bao giờ trả ra nội dung vùng `0x081E0000`.
- **BL-72** Phải xác thực trước khi xóa. Sai ba lần thì khóa 10 giây. Không dùng một mật khẩu chung cho mọi robot. Cách cấp khóa cho máy hoặc laptop chưa chốt.
- **BL-73** Mất kết nối 5 giây: hủy phiên, ở lại bootloader, chờ nạp lại từ đầu.
- **BL-74** Đọc được, **không cần xác thực**, phiên bản bootloader, phiên bản ứng dụng, model, mã chip, lý do ở lại bootloader, trạng thái nguồn motor, mức RDP. Máy chẩn đoán dựa vào mức RDP này để từ chối SWD.

## 10. Ảnh hưởng tới các repo khác

| Nơi | Phải đổi |
|---|---|
| `robot_s_rtos`, `robot_att`, MFF | Linker CM7 sang `0x08020000`, 896 KB; `VTOR`; clock HSE; ghi quyết định vào `decisions/` |
| `fwhub-tool`, `release` | Địa chỉ nạp CM7 đang cố định `0x08000000`; thêm khối xác nhận, chữ ký, ảnh bootloader |
| Flash Station | Khối thông tin CM7 dời tới `0x08020400`; bộ option byte chuẩn thêm `BCM4 = 0` và WRP; nạp bootloader trước |
| `fwhub-server` | Ký từng ảnh, hiện chỉ dự kiến ký bản phát hành |

Phải đổi đồng thời. **Nạp firmware kiểu cũ tại `0x08000000` sẽ đè lên bootloader** nếu WRP chưa bật.

## 11. Kiểm chứng

| # | Phép thử | Đạt khi |
|---|---|---|
| 1 | Nạp 50 lần liên tiếp | 50/50, mỗi lần robot khởi động đúng |
| 2 | Cắt nguồn ở 100 thời điểm ngẫu nhiên, gồm lúc xóa, ghi và ghi khối xác nhận | 100/100 vào lại bootloader và nạp lại được qua CAN |
| 3 | Rút máy giữa lúc nạp | Như trên |
| 4 | Ảnh sai 1 bit, sai chữ ký, sai model (SFF-02 vào SFF-01), CM7 và CM4 khác bản | Bị từ chối. Sai model và địa chỉ phải bị từ chối trước khi xóa |
| 5 | Địa chỉ trỏ vào bootloader, bản ghi mạng, khóa robot | Bị từ chối, ba vùng không đổi |
| 6 | Nguồn motor chưa ngắt, hoặc bật lại giữa chừng | Bị từ chối hoặc dừng; driver vẫn khóa |
| 7 | Ứng dụng cố ý treo | Vào bootloader sau ba lần reset |
| 8 | Nạp ở RDP 1 | Thành công, khóa robot và địa chỉ mạng còn nguyên |
| 9 | Không gắn X2 | Ứng dụng vẫn chạy, không phát lên CAN |
| 10 | Ghi lại bus motor suốt quá trình | Bootloader không gửi khung nào |

## 12. Cần quyết định

1. Tín hiệu báo nguồn motor đã ngắt: lấy từ đâu, chân nào.
2. UDS hay giao thức riêng.
3. Khóa ký: ai giữ, đổi khóa thế nào. Khóa công khai nằm trong sector chống ghi, nên đổi khóa phải qua SWD.
4. Cách xác thực máy hoặc laptop (BL-72).
5. Có cho nạp bản cũ hơn không (BL-25).

## 13. Errata STM32H755 liên quan (ES0445 Rev 7)

| Lỗi chip | Yêu cầu |
|---|---|
| FDCAN đồng bộ sai khi bật lọc cạnh | **BL-80** Không bật lọc cạnh (`EFBI`) |
| FDCAN đảo thứ tự khung khi dùng cả Tx buffer riêng và Tx FIFO | **BL-81** Chỉ dùng Tx FIFO |
| FDCAN tắt gửi lại tự động có thể gửi hỏng | **BL-82** Để bật gửi lại tự động |
| HASH nhận sai dữ liệu khi DMA1 và DMA2 cùng chạy | **BL-83** Đưa dữ liệu vào HASH bằng CPU, không dùng DMA |
| Hạ RDP hai lần liên tiếp có thể làm chip treo | Ghi vào quy trình Flash Station: truy cập backup SRAM trước khi hạ RDP; nếu treo thì tắt bật nguồn |

Bản Rev 7 không liệt kê lỗi đọc sai Message RAM khi dùng hai bộ FDCAN cho các phiên bản chip U, V, T, 4, 5, 6. Lỗi này từng có ở chip cũ hơn: **đọc mã phiên bản in trên STM32** của mỗi robot trước khi bật FDCAN2.
