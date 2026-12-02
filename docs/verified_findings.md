# OVMS-Lite — Verified findings (2026-12-02)

Sources:
- Firmware: `Open-Vehicle-Monitoring-System-3-3.3.006\vehicle\OVMS.V3\main\ovms_peripherals.h` (CONFIG_OVMS_HW_DEFAULT_GPIO_MAP + CONFIG_OVMS_HW_BASE_3_1)
- Schematics (in the clone): `vehicle\hardware\v3.3\Mainboard_SCH_v3.3_20211213.pdf`, `Modem_SCH_v3.3_20211213.pdf`
  (text decoded with stdlib script; positions only, wiring between labels NOT traced)
- sdkconfig: `vehicle\OVMS.V3\support\sdkconfig.default.hw31`

The clone also contains v3.3 PCB top/bottom PDFs, plus the v3.1/v3.2 schematics. There are no Eagle/KiCad source files.

## 1. ESP32 GPIO map — firmware vs handoff section 3: ALL MATCH

| GPIO | Firmware define | Schematic net |
|---|---|---|
| 18/19/23 | VSPI_PIN_CLK/MISO/MOSI | SP_CLK/SP_MISO/SP_MOSI |
| 5 | VSPI_PIN_MCP2515_1_CS → **can2** | SP_CS1 → U13 CS |
| 34 | VSPI_PIN_MCP2515_1_INT → **can2** | SP_INT1 → U13 INT |
| 27 | VSPI_PIN_MCP2515_2_CS → **can3** | SP_CS2 → U14 CS |
| 35 | VSPI_PIN_MCP2515_2_INT → **can3** | SP_INT2 → U14 INT |
| 21 | VSPI_PIN_MAX7317_CS | SP_CS3 |
| 14/15/2 | SDCARD_PIN_CLK/CMD/D0 | SD_CLK/SD_CMD/SD_DATA0 |
| 39 | SDCARD_PIN_CD | SD_DET |
| 25/26 | ESP32CAN_PIN_TX/RX → **can1** | CAN_TXD/CAN_RXD |
| 13 | MODEM_GPIO_RX (ESP32 receives) | MDM_TXD (modem-side name) |
| 4 | MODEM_GPIO_TX (ESP32 transmits) | MDM_RXD (modem-side name) |
| 36 | ADC1_CHANNEL_0 (12 V sense) | ADC_IN |
| 0 | MODULE_GPIO_SW2 (download / factory reset) | ESP32_IO0 |
| 32/33 | SWCAN INT/CS (only with optional external SWCAN board) | EXP_1/EXP_2 |

**Resolved:** CAN2 = U13 = SP_CS1/SP_INT1 (GPIO5/34). CAN3 = U14 = SP_CS2/SP_INT2 (GPIO27/35).
The MDM_TXD/MDM_RXD nets are named from the modem's side. Keep those names, and wire GPIO13 = ESP32 RX and GPIO4 = ESP32 TX.

## 2. MAX7317 port assignment (firmware)

| Port | Function |
|---|---|
| P0 | MDM_EN (modem PWRKEY drive, MODEM_EGPIO_PWR) |
| P1 | SW_CTL (EXT_12V switch; unused in Lite, leave as spare) |
| P2 | EGPIO_1 = CAN1 transceiver Rs (CAN1_RS) |
| P3 | EGPIO_2 = modem DTR (via TXS0104) |
| P4–P9 | EGPIO_3..EGPIO_8 (free; SWCAN option uses 3,4,6,7,8) |

## 3. ESP32 module — blocker 2 RESOLVED
The stock firmware is built for **16 MB flash** (`CONFIG_ESPTOOLPY_FLASHSIZE="16MB"`, partitions.csv), **PSRAM enabled** (`CONFIG_SPIRAM_SUPPORT=y`, size auto), flash DIO at 40 MHz.
→ Use **ESP32-WROVER-E-N16R8** (or -N16R4). This needs no partition change. ESP-IDF 3.x maps only 4 MB of the PSRAM, so R8 works and R4 is enough.

## 4. Mainboard power / USB (page 2)
- U1 AOZ1280CI, L1 4.7 µH, R1 15.8K / R21 49.9K → 0.8 V × (1 + 49.9/15.8) = 3.33 V (assuming 0.8 V FB; check the datasheet). C16 10 nF is the BST cap.
- Input: D1/D2/D3 STPS2L60 (EXT_12V, USB_5V OR'ing, +3V3 path). Ferrites FB1/FB2/FB3 are 30R. Bulk caps C1 470 µF, C2 220 µF, plus 100 nF (104) decoupling.
- **ADC divider CONFIRMED:** R29 **500K** (top, EXT_12V) / R30 **100K** (bottom) → ADC_IN, C30 100 nF. Ratio 1/6.
  The firmware default `system.adc factor12v` = 195.7 counts/V, and you can calibrate it per unit.
- CP2102 (U2): VDD/REGIN decoupling C5 100 nF, C19 10 µF, C6 100 nF. Auto-reset R22 470R, R25 12K (values on the sheet; check against Q1/Q2 when you draw it).
- U4 BTS452R / SW_12V: dropped as decided.

## 5. CAN (page 4)
Visually verified from the rendered page (PyMuPDF). The CAN2 and CAN3 circuits are identical:

| MCP2515 pin | Connection (CAN2 U13 / CAN3 U14) |
|---|---|
| 1 TXCAN / 2 RXCAN | → transceiver D (1) / R (4) |
| 3 CLKOUT/SOF | NC |
| 4, 5, 7 TX0RTS/TX1RTS/TX2RTS | tied together, 100K (R33 / R34) to +3V3 |
| 6, 15 NC | NC |
| 8 OSC2 / 9 OSC1 | 16 MHz crystal Y1/Y2, 22 pF caps C25/C26 and C27/C28 to GND |
| 10 Vss / 20 VDD | GND / +3V3 |
| 11 RX1BF + 12 RX0BF | tied together → **transceiver Rs (pin 8)**, 10K pull-up (R11 / R13) |
| 13 INT | SP_INT1 / SP_INT2 |
| 14 SCK, 16 SI, 17 SO | SP_CLK, SP_MOSI, SP_MISO |
| 18 CS | SP_CS1 / SP_CS2, 10K pull-up (R10 / R12) |
| 19 RESET | 10K pull-up (R31 / R32), no other drive |

- SN65HVD233D (U10/U11/U12): pin 2 GND, pin 3 +3V3, **pin 5 LBK = NC** on all three. CANH/CANL go straight to the CANx_H/L nets.
- **This is why Rs goes to RXnBF:** the firmware (`mcp2515.cpp:831/836`) writes BFPCTRL = 0b00001100 (RXnBF driven low → transmitter on) for active mode and 0b00111100 (high → Rs high = standby, listen-only) for listen mode. The 10K pull-up keeps the transceiver in standby until the MCP2515 is configured. **This must be copied exactly**, or listen-only mode on CAN2/3 won't work.
- CAN1 U12: Rs (pin 8) = CAN1_RS = EGPIO_1 (MAX7317 P2), D = CAN_TXD (GPIO25), R = CAN_RXD (GPIO26), LBK NC. There is no pull-up on CAN1_RS on this sheet.
- Decoupling C10–C15, 100 nF each.

## 6. Modem board (single sheet)
- U1 AOZ1280CI: R2 **12.5K** / R3 **49.9K** → 0.8 × (1 + 49.9/12.5) = **3.99 V** VBAT. R1 10K, L1 4.7 µH, C5 10 nF BST, D3 STPS2L60. Bulk C1 100 µF + C2 220 µF (the datasheet wants ≥300 µF, and this gives 320 µF).
- U3 TXS0104EPWR (VCCA = VDD_1V8P from modem pin 60, VCCB = +3V3): modem RXD ↔ MDM_RXD, TXD ↔ MDM_TXD, DTR ↔ EGPIO_2. 4th channel unused.
- PWRKEY: Q2 8050, R16 47K / R17 47K, from MDM_EN; S1 pushbutton; C20 100 nF, D1 ESD.
- NETLIGHT: Q1 8050, R13 4.7K, R15 47K, R14 2K, LED D5 from VBAT.
- **R18 4.7K (verified):** pulls **pin 54 FLIGHTMODE** up to VDD_1V8P, with ESD diode D2 to GND, so flight mode stays off. It is NOT on BOOT_CFG0.
- **Pin 85 BOOT_CFG0, COEX1/2/3 (83/84/86), RESET (4), STATUS, USIM_DET, SPI, SD, PCM and keypad pins: unconnected.**
- PWRKEY (verified): MDM_EN → R16 47K → Q2 (8050) base, R17 47K base to GND. Emitter to GND, collector to PWRKEY (pin 3), with C20 100 nF + D1 ESD to GND, and S1 to GND.
- Modem USB_VBUS (pin 11) = USB_5V; VDD_1V8 (pin 15) = VDD_1V8P, which feeds TXS0104 VCCA and R18.
- Antenna pins: GNSS_ANT pin 77, MAIN_ANT pin 82, AUX_ANT pin 59. UART: RXD pin 68, TXD pin 71, DTR pin 72.
- GNSS bias: R5 10R, L2 47 nH, R4 0R, **C6 33 pF** (the handoff said C13; C13 33 pF is on the SIM side). The MAIN and AUX antenna pi-networks (R6–R9, C8–C11) are 0R/NC.
- Nano-SIM J4: R10–R12 22R, D6 SP0504BAHTG, C12 100 nF, C13 33 pF.
- J5: a micro-USB for the modem's own USB (debug/firmware update) with D4 SP0503BAHT. Optional in Lite; a test-pad header is recommended.

## 7. Still open
1. ~~SIM7600G-H footprint~~: DONE. `OVMS_Lite.pretty/SIM7600G-H.kicad_mod` is generated by `tools/gen_sim7600_fp.py` from Hardware Design V1.08: Fig 2 (p15) for pin numbering, Fig 4 (p23) for the land pattern.
   - Fig 4 is Fig 2 rotated 90° CW with **no mirror**: the 21-pad side, the "1 PIN" mark and the chamfered pad 120 all agree. The footprint uses Fig 2's orientation, with pin 1 on the left side, second position from the top.
   - Outer pads 0.6×2.0 mm, centred on the module edge (±15), 1.0 mm pitch. Inner pads 1.1×1.6 at ±12.0, 1.8 mm pitch. Centre pads 3.1 mm at a 4.0 mm pitch with paste reduced 20 %, and pad 120 has a 1.0 mm chamfer.
   - 2.4 mm F.Cu keep-out at (−12.6, −9.5). Courtyard 34×34 (the datasheet keep-out).
   - Verified by overlaying the pads on the datasheet image (all 135 coincide) and by a KiCad 10 `kicad-cli fp export svg` render.
   - Registered in the project fp-lib-table as `OVMS_Lite`. The symbol's Footprint field is now `OVMS_Lite:SIM7600G-H`.
   - **Before ordering:** print the footprint 1:1 and check it against a real module.
2. ~~SN65HVD233 Rs/LBK wiring and R18~~: resolved (sections 5 and 6).
3. AOZ1280CI V_IN max and V_FB (assumed 0.8 V): check the datasheet before choosing the input TVS.
