# OVMS-Lite V1: original handoff brief (historical)

> **Status:** kept for the record. Several "unverified" items below were resolved later. The current source of truth is
> [verified_findings.md](verified_findings.md) and [design_review.md](design_review.md).
> Notable updates since this brief:
> - The CAN2/CAN3 CS/INT mapping is verified: CAN2 = GPIO5/34, CAN3 = GPIO27/35.
> - The ESP32 module is **ESP32-WROVER-E-N16R8**: the stock firmware needs 16 MB flash + PSRAM.
> - The SIM7600G-H footprint was built from datasheet V1.08 and verified.
> - The board adds 1S LiPo backup, a hardware read-only switch, 6× M3 holes and an optional fan connector.
> - IO0 is tied to IO2/SD_DATA0 exactly as on v3.3 (this brief said "NOT SD"; the v3.3 schematic shows the tie).

---

## 1. Goal
Design a lower-cost, self-manufacturable OVMS v3-compatible module that:
- Runs **stock OVMS firmware** with no firmware changes (every firmware-visible interface identical to the official OVMS v3.3 hardware)
- Plugs **directly into the OBD-II port** (no DB9/DA26 cable)
- Target car: **Smart ForFour EQ (453)**; must stay usable on other vehicles
- Has 3 CAN buses, SIM7600G-H LTE + GNSS, Wi-Fi/BT (ESP32), microSD, USB-C console/programming
- Is cost-effective and assemblable through **PCBWay** (parts sourced from LCSC where possible)

## 2. Environment and file locations
- KiCad project: `C:\home\claude\OVMS-Lite\` (OVMS-Lite.kicad_pro/sch/pcb, OVMS_Lite.kicad_sym)
- OVMS source clone: `C:\home\claude\Open-Vehicle-Monitoring-System-3-3.3.006`
- Reference documents: `Mainboard_SCH_v3_3_20211213.pdf`, `Modem_SCH_v3_3_20211213.pdf`,
  `sim7600g_sim7600g-h_hardware_design_v1_00.pdf`. The V1.08 datasheet was used later.
- MCP servers: KiCad MCP (swig backend), Filesystem MCP

## 3. GPIO map (read from official mainboard schematic page 3, U5 ESP32_WROVER)
| ESP32 GPIO | Net |
|---|---|
| 36 | ADC_IN |
| 39 | SD_DET |
| 34 | SP_INT1 |
| 35 | SP_INT2 |
| 32 | EXP_1 |
| 33 | EXP_2 |
| 25 | CAN_TXD (CAN1 native) |
| 26 | CAN_RXD (CAN1 native) |
| 27 | SP_CS2 |
| 14 | SD_CLK |
| 12 | UNCONNECTED (strapping pin) |
| 13 | MDM_TXD |
| 15 | SD_CMD |
| 2 | SD_DATA0 |
| 0 | ESP32_IO0: boot button S2 + Q2 (driven by RTS) |
| 4 | MDM_RXD |
| 5 | SP_CS1 |
| 18 | SP_CLK |
| 19 | SP_MISO |
| 23 | SP_MOSI |
| 21 | SP_CS3 (MAX7317 CS and 74AHC1G125 OE) |
| 22 | unused (labelled FL_CS2) |
| TXD0 (GPIO1) | CSL_RXD net (to CP2102 RXD) |
| RXD0 (GPIO3) | CSL_TXD net (to CP2102 TXD) |
| EN | ESP32_EN: reset button S1 + Q1 (driven by DTR) |

An earlier handover's GPIO map was wrong on 11 pins; DTR/RTS drive S8050 auto-reset transistors, not GPIOs.

## 4. Official architecture to replicate (mainboard v3.3)
- **3.3 V:** AOZ1280CI buck; input EXT_12V via STPS2L60 diodes. **SW_12V** (BTS452R) is dropped; SW_CTL is kept as a spare expander pin.
- **ADC_IN:** 12 V divider. Keep the official values (firmware calibration factor).
- **USB console:** CP2102 with auto-reset (S8050, 12K), reset/boot buttons.
- **I/O expander:** MAX7317AEE on SPI, CS = SP_CS3; 74AHC1G125 gates DOUT onto MISO.
- **CAN:** CAN1 = ESP32 native + SN65HVD233; CAN2/CAN3 = MCP2515 (16 MHz) + SN65HVD233. CAN1 Rs from EGPIO_1. 120R termination on solder jumpers, open by default.
- **Protection:** SP0503/SP0504 TVS arrays.
- **Modem board:** AOZ1280 → ~4.0 V VBAT, TXS0104E 1.8 V↔3.3 V, PWRKEY via 8050 from MDM_EN, NETLIGHT LED, DTR from EGPIO_2, active-GNSS bias, nano-SIM with 22R + ESD; BOOT_CFG0 must not be pulled up.

## 5. SIM7600G-H notes
135 pads, 30×30×2.9 mm LCC; VBAT 3.4–4.2 V, 2 A peaks, ≥300 µF bulk; digital I/O 1.8 V; PWRKEY ≥100 ms low.
Reserved pads are left open.

## 7. Open items at handoff
1. Verified SIM7600G-H footprint
2. ESP32 module with PSRAM
3. Input range / load-dump TVS
4. Missing library symbols
5. Mainboard pages 2 and 4 not yet viewed

## 8. Changes vs official design
- **Removed:** DB9, DA26, expansion header, modem-to-mainboard connector (the boards are merged), BTS452R/SW_12V.
- **Direct male OBD-II:** pin 16 = +12 V, 4/5 = GND, 6/14 = CAN1 H/L. Optional jumpers route CAN2/CAN3 to spare OBD pins.

## 9. Safety note (Smart 453)
Third-party OBD devices may corrupt the HV battery contactor cycle counter. Bench-test on another vehicle or a CAN simulator before leaving the board in the Smart. Match the official sleep current.

## 10. Suggested next steps (as written then)
1. Verify the GPIO table against the firmware source.
2. View mainboard pages 2 and 4.
3. Get a verified SIM7600G-H footprint.
4. Build the schematic: Power → ESP32/MAX7317/CP2102 → CAN ×3 → Modem/SIM/antennas/SD → OBD-II.
5. ERC, PCB (4-layer), DRC, Gerber/BOM/CPL.
6. Prototype and validate.
