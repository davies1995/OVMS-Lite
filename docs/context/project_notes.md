# OVMS-Lite: project notes (state as of 2026-12-08, rev A + Li-Po UVLO, ready for assembly quotes)

## What it is
An OVMS v3.3-compatible module (ESP32-WROVER-E-N16R8 + 3× CAN + SIM7600G-H) that plugs straight into OBD-II and runs
**stock OVMS firmware**. Target car: Smart ForFour EQ 453 (the smarteq vehicle module uses CAN1 @500k only, OBD 6/14).
Built for turnkey assembly (PCBWay or JLCPCB). The fab package is in `fab/`.

## Status
- Schematic generated from `tools/design.py`: ERC 0.
- PCB routed: 61×120 mm, 4 layers, parts on both sides.
- DRC: 0 errors, 0 warnings, 0 unconnected, schematic parity 0.
- Verification: firmware interface 46/46 (incl. car and Li-Po cut-offs), OVMS v3.3 component-level 64/64, SIM7600G-H pin table 135/135.
- BOM: every LCSC number checked against the LCSC catalogue (`tools/bom_sources.py`). `tools/make_fab.py` builds the BOM, CPL, Gerbers and loose-items list.
- Repo: https://github.com/davies1995/OVMS-Lite (public). `C:\home\claude\OVMS-Lite` is the working copy.

## Decisions (confirmed with the owner)
| Topic | Decision |
|---|---|
| Firmware | Stock OVMS v3. Every firmware-visible pin is identical to v3.3, including IO0 tied to IO2/SD_DATA0 |
| ESP32 | WROVER-E **N16R8** (stock sdkconfig: 16 MB flash, SPIRAM on); pins 27/28 NC (PSRAM) |
| Battery | 1S LiPo 3.7 V 5000 mAh, JST-PH 2.0 (board socket S2B-PH-SM4-TB, pin 1 = +, check pack polarity) |
| Power | OBD16 → PTC 1.1 A/48 V (1812L110/48QR: no 1812 1.1 A/60 V part is stocked) → SMBJ33CA → SS310 → TPS54360 → V5 (5.0 V). USB VBUS → SS34 → V5. TP4056 (600 mA, NTC 3–45 °C) → VBAT. Load-share: V5 → SS54 → VSYS; VBAT → AO3401A (on when V5 absent) → VSYS. TPS62130 → VBAT_MDM 3.94 V; TLV62569 → +3V3. Both bucks run at 100 % duty on battery |
| Car-battery cut-off | REF3025 + TLV7031 + 11-turn trimmer RV1 → Q7 2N7002 pulls TPS54360 EN low below the set point, so the board runs from the Li-Po. Cut-off = 10.1 × V(TP3) (1 M / 110 k divider), ~0.6 V hysteresis, ~9.9–13.9 V. JP10 disables it (needed with no Li-Po). The firmware ADC keeps reading the car battery |
| Charging | TP4056 from V5, so the Li-Po charges from the car and from USB-C |
| Read-only switch | Hardware: 74LVC1G32 OR of (firmware Rs control, CAN_RO) drives each SN65HVD233 Rs. 100 k pull-up = fails read-only. Amber LED. Readable on MAX7317 P9 via 10 k |
| Fan (optional) | **3.3 V** fan (≤ 150 mA) on JST-XH 2-pin, AO3401A high-side from +3V3 (silk "FAN 3.3V"; was mislabelled 3.7 V until 2026-12-08), gate pulled to +3V3, driven by EGPIO_5 (MAX7317 P6). `egpio output 6 0` = on, `6 1` = off. JP8 = always-on |
| Mounting | 6× M3 plated GND: H1/H2 either side of the OBD plug, H3/H5 left edge, H4 top-right, H6 right edge; none near the ESP32 antenna |
| Edge access | USB-C, microSD and the R/O switch on the left edge; battery socket on the right edge; U.FL MAIN/AUX at the top edge |
| Jumpers | All are 2.54 mm 1×2 pin headers (JP1–JP10) with 10 loose long-handle shunts, all open by default. JP1–3 = 120 Ω terminations (as v3.3 R35–37 / J4–J6), JP4–7 = CAN2/CAN3 to OBD 3/11 and 12/13 (replaces v3.3's vehicle-specific cable), JP8 fan always on, JP9 Li-Po sense → EXP_1, JP10 cut-off disable. Full OBD 1–16 table in the README |
| OBD plug | Jiatel CR-PG001 90° J1962M (4.00 mm pitch, rows 3.00 mm, tails 3.5 / 6.5 mm behind the rear face). The owner treats generic plugs of the same style as interchangeable. Meter-check pin 16 |
| Modem extras (datasheet) | 2×150 µF/10 V tantalum + 2×22 µF (TPS62130: 1.0 µH, FSW = GND / 2.5 MHz, LC corner ~8.8 kHz) + 1 µF + 100 nF + 33 pF + 10 pF on VBAT; 5 V TVS ESD56151W05; test pads TP1 (USB_BOOT, pad 85; must never be pulled up) and TP2 (VDD_1V8) |
| Removed vs v3.3 | DB9/DA26, SW_12V (BTS452R), modem-board connector, D16 (ESD on unused SD DAT1–3) |

## MAX7317 port map (firmware)
P0 MDM_EN (modem PWRKEY), P1 SW_CTL (spare), P2 EGPIO_1 = CAN1 Rs, P3 EGPIO_2 = modem DTR, P4–P8 EGPIO_3–7
(expansion header J1, not fitted; EGPIO_5 also drives the fan), P9 EGPIO_8 = R/O switch sense.
Pull-ups 10 k on CS, P0–P3 (as v3.3).

## Tooling setup on the owner's PC
- KiCad 10.0.8. Board scripts run with `C:\Program Files\KiCad\10.0\bin\python.exe` (pcbnew SWIG). Schematic and check scripts run with normal Python 3.11 (PyMuPDF installed for PDF work).
- Freerouting 2.6.0 jar at `%USERPROFILE%\.kicad-mcp\freerouting.jar`, run with Temurin JDK 25. Call java directly: the KiCad MCP server started before Java existed.
- git and GitHub CLI (winget), logged in as davies1995. The commit email is the GitHub no-reply address only.

## Ordering notes (BOM matching at the assembler)
- **Not on LCSC, use global sourcing:** MAX7317AEE+ (U6; no alternative, the stock firmware needs it), SIM7600G-H **LCC** (U16; reject -PCIE, -M2 and plain SIM7600G), Jiatel CR-PG001 (J9, THT).
- J2 nano-SIM = GCT SIM8060-6-1-14-00-A (C2943124): same land as -6-0- per the GCT drawing. Never accept other auto-matched holders.
- U.FL J3–J5: if C88374 is short, use TE 1909763-1 (C392444) or BWIPX-1-001E (C496552), which have the same land.
- SW1/SW2/SW4 = C&K KMR241GLFS (C221682), same KMR2 land, swapped for JLC stock.
- Shunts are in `fab/OVMS-Lite_loose_items.csv`, not the BOM (the uploader rejects designators that are not in the CPL). Add them as an order remark.
- Board: 4 layers, 1.6 mm, 0.2 mm min track / 0.2 mm min drill, ENIG recommended, no impedance control.

## Open items
1. Prototype bring-up (2–5 boards): buck and cut-off, load-share to Li-Po, modem registration, 3 × CAN with stock firmware, fit of substituted parts (L2 Sunlord WPN4020, C42/C43 7343-19 tantalum on the D-case land).
2. Meter-check OBD pin 16 / pins 4–5 on the actual plug; check battery pack polarity (J10 pin 1 = +).
3. Mechanical fit at the Smart's OBD socket (board is 120 mm long), and measure the sleep current.
4. Keep the R/O switch in READ-ONLY on the Smart (HV contactor counter warning). In R/O the firmware may log CAN TX errors or go bus-off on a bus it started in active mode, and polled values do not arrive (README).
5. Backup limits: full modem service down to a cell of ~3.7 V (LTE) or ~3.8 V (2G/3G). Li-Po UVLO (U21, added 2026-12-08): both bucks off below VSYS 3.33 V, back on above 3.73 V (in practice when car/USB returns). Car cut-off U19/U20 now run from VSYS.
6. First-board checks (README): R/O LED vs slider, VBAT_MDM scope at TX bursts (>= 3.4 V), cut-off hysteresis.
