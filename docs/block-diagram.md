# Sơ đồ khối, board B

```mermaid
flowchart LR
  CONV["Converter 24 V của robot<br/>còn điện khi motor đã ngắt"]
  subgraph B["Board B"]
    J2["J2 Micro-Fit 2 chân"] --> F["Cầu chì 1 A chậm, thay được"]
    F --> TV["TVS SMCJ60CA"]
    F --> LED["LED báo VIN"]
    U1["TCAN3413"] <--> TERM["2 × 60.4 Ω + 4.7 nF<br/>cố định"]
    TERM <--> E1["ESD2CANFD24"]
    J3["J3 JST XA 8 chân"] <-->|"FDCAN2_TX, FDCAN2_RX, CAN_STB"| U1
    J3 -->|3V3| U1
    J4["J4 SWD: MIPI10 đề xuất, hoặc STDC14"] <-->|"SWDIO, SWCLK, SWO, NRST"| E2["2 × TPD4E05U06"]
    J4 -->|"VTREF qua 1 kΩ"| E2
    E2 -->|"PLUG_DET, pull-up 10 kΩ"| J3
    J1["J1 Micro-Fit 2×8"]
    TV --> J1
    E1 <--> J1
    E2 <--> J1
    SH["SHELL: 1 MΩ, 4.7 nF về GND"]
  end
  CONV --> J2
  subgraph N["NUCLEO-H755ZI-Q"]
    CN12["CN12: PB6, PB12, PC7, PB15, GND<br/>CN11-16: 3V3"]
    CN5["CN5, 10 chân"]
  end
  CN12 <-->|"dây tối đa 30 cm"| J3
  CN5 <-->|"cáp dẹt tối đa 15 cm"| J4
  J1 <-->|"dây tối đa 15 cm"| PT["Ổ PT02E-14-19S trên vỏ robot"]
  PT --- SH
  PT <-->|cáp máy| A["Board A"]
```

UART (J1 chân 5 và 13) để trống. ESD đặt sát J1.
