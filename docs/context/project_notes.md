# OVMS-Lite: project notes (state as of 2026-12-02, rev A)

## What it is
An OVMS v3.3-compatible module (ESP32-WROVER-E-N16R8 + 3× CAN + SIM7600G-H) that plugs straight into OBD-II and runs
**stock OVMS firmware**. Target car: Smart ForFour EQ 453 (the smarteq vehicle module uses CAN1 @500k only, OBD 6/14).
Built for PCBWay assembly.

## Status
- Schematic generated from `tools/design.py`: ERC 0.
- PCB routed: 61×120 mm, 4 layers, parts on both sides.
- DRC: 0 errors, 0 warnings, 0 unconnected, schematic parity 0.
- Verification: firmware interface 40/40, OVMS v3.3 component-level 64/64, SIM7600G-H pin table 135/135.
- Repo: https://github.com/davies1995/OVMS-Lite (public). `C:\home\claude\OVMS-Lite` is the working copy.

## Decisions (confirmed with the owner)
| Topic | Decision |
|---|---|
| Firmware | Stock OVMS v3. Every firmware-visible pin is identical to v3.3, including IO0 tied to IO2/SD_DATA0 |
| ESP32 | WROVER-E **N16R8** (stock sdkconfig: 16 MB flash, SPIRAM on); pins 27/28 NC (PSRAM) |
| Battery | 1S LiPo 3.7 V 5000 mAh, JST-PH 2.0 (board socket S2B-PH-SM4-TB, pin 1 = +, check pack polarity) |
| Power | OBD16 → PTC 1.1 A/60 V → SMBJ33CA → SS310 → TPS54360 → V5 (5.0 V). USB VBUS → SS34 → V5. TP4056 (600 mA, NTC 3–45 °C) → VBAT. Load-share: V5 → SS54 → VSYS; VBAT → AO3401A (on when V5 absent) → VSYS. TPS62130 → VBAT_MDM 3.94 V; TLV62569 → +3V3. Both bucks run at 100 % duty on battery |
| Read-only switch | Hardware: 74LVC1G32 OR of (firmware Rs control, CAN_RO) drives each SN65HVD233 Rs. 100 k pull-up = fails read-only. Amber LED. Readable on MAX7317 P9 via 10 k |
| Fan (optional) | JST-XH 2-pin, AO3401A high-side from +3V3, gate pulled to +3V3, driven by EGPIO_5 (MAX7317 P6). `egpio output 6 0` = on, `6 1` = off. JP8 = always-on |
| Mounting | 6× M3 plated GND: H1/H2 either side of the OBD plug, H3/H5 left edge, H4 top-right, H6 right edge; none near the ESP32 antenna |
| Edge access | USB-C, microSD and the R/O switch on the left edge; battery socket on the right edge; U.FL MAIN/AUX at the top edge |
| CAN2/3 on OBD | Optional solder jumpers JP4–JP7 to OBD 3/11 and 12/13 (open). 120 Ω terminations on JP1–JP3 (open) |
| Modem extras (datasheet) | 2×220 µF tantalum + 1 µF + 100 nF + 33 pF + 10 pF on VBAT; 5 V TVS ESD56151W05; test pads TP1 (USB_BOOT, pad 85; must never be pulled up) and TP2 (VDD_1V8) |
| Removed vs v3.3 | DB9/DA26, SW_12V (BTS452R), modem-board connector, D16 (ESD on unused SD DAT1–3) |

## MAX7317 port map (firmware)
P0 MDM_EN (modem PWRKEY), P1 SW_CTL (spare), P2 EGPIO_1 = CAN1 Rs, P3 EGPIO_2 = modem DTR, P4–P8 EGPIO_3–7
(expansion header J1, not fitted; EGPIO_5 also drives the fan), P9 EGPIO_8 = R/O switch sense.
Pull-ups 10 k on CS, P0–P3 (as v3.3).

## Tooling setup on the owner's PC
- KiCad 10.0.8. Board scripts run with `C:\Program Files\KiCad\10.0\bin\python.exe` (pcbnew SWIG). Schematic and check scripts run with normal Python 3.11 (PyMuPDF installed for PDF work).
- Freerouting 2.6.0 jar at `%USERPROFILE%\.kicad-mcp\freerouting.jar`, run with Temurin JDK 25. Call java directly: the KiCad MCP server started before Java existed.
- git and GitHub CLI (winget), logged in as davies1995. The commit email is the GitHub no-reply address only.

## Open items before fab
1. **OBD-II male connector footprint is a placeholder.** Get the purchased connector's drawing, make the footprint, then re-place and re-route the bottom strip.
2. LCSC numbers + BOM/CPL for PCBWay. The LCSC numbers in design.py are unverified and ignored; download the JLCPCB DB or check LCSC.
3. ~~TPS54360 compensation~~: done 2026-12-03. TI SLVSBB4G example values are adopted (8.2 µH, 13.0 k / 6.8 nF / 39 pF, UVLO 523 k / 84.5 k); PM ≥ 69° (`tools/tps54360_loop.py`). Still open: confirm the TPS62130 FSW tie.
3a. SW3 is resolved: **E-Switch EG1215AA** (primary), with C&K PCM12SMTR (EOL) as alternate. Same footprint (`SW_SPDT_PCM12`, checked against both datasheets) and same direction. Note: EG1215 operating range is −20…70 °C; LCSC stock is low, but the PCM12 is a fallback on the same pads. The legends follow the datasheet: slider at the pin-1 (+3V3) end = R/O, at the pin-3 (GND) end = R/W. They are placed by `silk_tidy.py` (R/O) and `sw3_rw_label.py` (R/W, fixed spot).
4. Battery polarity, mechanical fit at the Smart's OBD socket (board is 120 mm long), sleep-current measurement.
5. Firmware: on battery the 12 V reading drops to 0. Review the 12 V alert and power settings. Keep the switch in READ-ONLY on the Smart (HV contactor counter warning).
