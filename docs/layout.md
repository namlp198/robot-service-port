# Đặt linh kiện, board B

Board 60 × 45 mm, 4 lớp, 4 lỗ M3 không mạ cách nhau 53 × 38 mm. Toàn bộ 52 linh kiện và test point ở mặt trên, vì mặt dưới hướng vào robot.

Tọa độ tính từ góc trên bên trái, nhìn từ mặt trên. Ảnh: [mặt trên](../outputs/board-top.png), [mặt dưới](../outputs/board-bottom.png), [3D](../outputs/board-3d.png), [bản vẽ có tên linh kiện](../outputs/board-placement.pdf).

## 1. Vị trí và lý do

| Khối | Vị trí | Lý do |
|---|---|---|
| J1 | Cạnh ngắn bên trái, thân nhô 1 mm | Cùng hướng và thứ tự chân với board A: SWD ở trên, CAN ở giữa, VIN ở dưới |
| 24 V: J2, F1, D1 | Dải dưới, đi từ phải sang trái tới J1 | Không cắt qua SWD và CAN. F1 thay được từ mặt trên |
| CAN: D4, R6, R7, L1, U1 | Dải giữa, từ J1 sang phải | ESD rồi điện trở kết thúc sát connector; CANH và CANL đối xứng, không có nhánh dài |
| ESD D5, D6 | Sát hàng chân trong của J1 | D5 cho SWDIO, SWCLK, SWO, NRST; D6 cho VTREF, PLUG_DET |
| SWD: J4, R8–R13 | Góc trên, giữa board | Trở nối tiếp cạnh J4, dây sang trái tới D5 |
| J3 | Cạnh ngắn bên phải | Dây tới STM32 đi ngược phía J1. Khác họ với J2 nên không cắm nhầm 24 V |
| J5, R16, C6 | Góc dưới bên trái | Dây vỏ PT ngắn, xa tín hiệu |
| LED 24 V | Mép dưới, cạnh F1 | Sáng khi có 24 V và cầu chì còn tốt |

`checks/check_placement.py` đo các yêu cầu trên. Giới hạn trong script là mục tiêu tự đặt, vì datasheet chỉ ghi "càng gần càng tốt".

VTREF phải chạy cắt ngang cặp CAN để tới D6 rồi lên J4. Đường này chỉ đo mức DC và có 1 kΩ nối tiếp nên chấp nhận.

## 2. Stackup

JLCPCB `JLC04161H-7628`, dày 1.6 mm, giống board A: F.Cu tín hiệu, In1.Cu GND liền, In2.Cu 3V3 và GND, B.Cu tín hiệu. Kích thước từng lớp ở `docs/layout.md` của board A.

## 3. Luật thiết kế

| Nhóm net | Khoảng cách | Bề rộng mặc định | Net |
|---|---|---|---|
| VIN60 | 0.6 mm | 1.0 mm | VIN, VIN_24V |
| SHELL | 1.0 mm | 1.0 mm | SHELL |
| Power | 0.2 mm | 0.8 mm | +3V3 |
| Còn lại | 0.15 mm | 0.2 mm | |

0.6 mm theo IPC-2221, dây ngoài không phủ, 51–100 V. Con số này lấy từ kiến thức chung, chưa mở được bản tiêu chuẩn.

## 4. Còn mở

- Ảnh 3D: J1, J2, J3 và đế cầu chì là khối đơn giản, vì thư viện trên máy không có model. Không dùng để thiết kế vỏ hay giá đỡ.
- Tên linh kiện nhỏ chỉ có trên bản vẽ lắp ráp, không in lên board.
