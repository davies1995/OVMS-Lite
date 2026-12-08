# OVMS-Lite rev A: design review against the brief (2026-12-02, pre-routing)

Automated checks were run on the exported netlist:
- `tools/verify_fw.py`: **40/40 PASS**. Every stock-firmware pin from `ovms_peripherals.h` (default map, HW 3.1+) is traced to the peripheral pin it must reach, including paths through series resistors and the TXS0104E level shifter.
- `tools/audit_fp.py`: every symbol pin has a pad. The S8050 TO-92/SOT-23 trap is fixed (Q_NPN_BEC).
- KiCad ERC: 0 violations. KiCad DRC: 0 errors; only the unrouted ratsnest remains.

## Brief requirements

| # | Requirement | Status | Evidence / notes |
|---|---|---|---|
| 1 | Runs **stock OVMS firmware** with identical firmware-visible interfaces | PASS | Checks cover SPI (18/19/23), CAN2 CS5/INT34, CAN3 CS27/INT35, MAX7317 CS21 + 74AHC1G125 MISO gate, SD 14/15/2/CD39, TWAI 25/26, modem UART 13/4 via TXS0104E, MAX7317 P0 PWRKEY, P2 CAN1 Rs, P3 DTR, P0–P3 10K pull-ups, MCP2515 RXnBF→Rs, ADC GPIO36 500K/100K (factor 195.7), IO0+IO2 tie + boot button, CP2102N auto-reset, GPIO12/16/17 free |
| 2 | ESP32 with **PSRAM, 16 MB flash** | PASS | ESP32-WROVER-E-N16R8 (stock sdkconfig: 16MB, SPIRAM on). Land pattern from Espressif datasheet v2.4 Fig 15 |
| 3 | Plugs **directly into OBD-II** (male) | PASS | Jiatel CR-PG001 right-angle plug, footprint from its drawing rev C. Pinout 16 = +12 V, 4/5 = GND, 6/14 = CAN1, 3/11 and 12/13 optional CAN2/CAN3 (see the README pinout table). Meter-check pin 16 on the part before soldering. |
| 4 | Target Smart 453, usable on other cars | PASS | smarteq uses CAN1 @500k (OBD 6/14). CAN2/CAN3 can be routed to OBD 3/11 and 12/13 by 2.54 mm jumper headers (open). 120R terminations on jumper headers, open by default (v3.3: R35–R37 on headers J4–J6) |
| 5 | 3 CAN buses | PASS | CAN1 TWAI + SN65HVD233; CAN2/3 MCP2515 16 MHz + SN65HVD233, as v3.3. NUP2105L ESD on each bus |
| 6 | SIM7600G-H LTE + GNSS | PASS | Verified 135-pad footprint; VBAT 3.94 V buck (3 A, 1.0 µH, 2.5 MHz) + ~324 µF effective bulk (datasheet ≥300 µF; LC corner 8.8 kHz, TI-stable); MAIN/AUX/GNSS on U.FL; active-GNSS bias as v3.3; nano-SIM with 22R + ESD; FLIGHTMODE pulled high; BOOT_CFG0 floating |
| 7 | Wi-Fi/BT | PASS | WROVER-E PCB antenna flush with the board end; copper keep-out on all layers; no holes or metal near it |
| 8 | microSD | PASS | Hirose DM3AT, 10K pull-ups on all lines, ESD, card detect on GPIO39. Card inserts from the **left edge** |
| 9 | USB-C console/programming | PASS | CP2102N (bus-powered like v3.3), CC 5.1K, USBLC6 ESD, auto-reset. On the **left edge next to the microSD** |
| 10 | Cost-effective / PCBWay + LCSC | OPEN | 4-layer 61×120 mm, parts on both sides (double-sided assembly costs more). **LCSC numbers not yet filled** (to do from the JLCPCB/LCSC database) |

## Added requirements

| Requirement | Status | Notes |
|---|---|---|
| Battery backup that keeps running when the car is unpowered | PASS | 1S LiPo 5000 mAh on JST-PH (S2B-PH-SM4 socket, right edge). TP4056 charges at 600 mA, only between ~3 °C and 45 °C (board NTC). P-FET load-sharing switches VSYS to the battery when 12 V/USB disappears. Both bucks run at 100 % duty on battery |
| Female socket for the battery's PH2 plug | PASS | Board header S2B-PH-SM4-TB. **Check pack polarity** (pin 1 = + assumed) |
| Male OBD-II at the board end | PASS (placeholder) | Bottom edge; see #3 |
| Read-only / read-write switch | PASS | Slide switch on the left edge, **slider faces out**. Read-only forces all three transceivers' Rs high (receive only, transmitter off) through 74LVC1G32 OR gates. Fails safe to read-only (100K pull-up). Amber LED. Firmware can read it: `egpio input` port 9 |
| ≥6 mounting holes, 2 either side of the OBD plug | PASS | 6× M3 plated (GND): H1/H2 beside the OBD plug, H3/H5 left edge, H4 top-right, H6 right edge. None near the ESP32 antenna |
| USB-C on the side, by the microSD | PASS | Both on the left edge, adjacent |

## Electrical sanity checks (beyond the brief)

- **12 V input:** OBD pin 16 → PTC 1.1 A / **48 V** (see 'Input fuse rating' below) → SMBJ33CA (bidirectional, clamp ~53 V) → SS310 reverse diode → TPS54360 (60 V). Worst-case input ≈ 0.7 A at 12 V (modem 1 A @3.94 V + ESP + 600 mA charging) is under the PTC hold current.
- **TPS54360 loop: confirmed and corrected (2026-12-03).** TI's datasheet example (SLVSBB4G §8.2, Fig 34) is this exact stage: 8.5–60 V → 5 V / 3.5 A at 600 kHz, RT 162 k, 2 × 47 µF, FB 53.6 k / 10.2 k, B560C-class diode, 2 × 2.2 µF / 100 V input.
  - Rev A had compensation 31.6 k / 4.7 nF / 47 pF, L 6.8 µH and UVLO 100 k / 17.4 k.
  - The loop model (`tools/tps54360_loop.py`: gm_ea 350 µS, gm_ps 12 A/V, sampling double pole with Q swept 0.5–2) showed crossover up to 73 kHz and a worst-case phase margin of 34° (40 µF derated, light load). The inductor was also below TI's 7.3 µH minimum at 60 V in.
  - Changed to TI's values: **L1 8.2 µH (Isat ≥ 5.5 A), R8 13.0 k, C6 6.8 nF, C7 39 pF, R3/R4 523 k / 84.5 k**.
  - Result: crossover 14–35 kHz, **phase margin ≥ 69°** in every case, UVLO start 8.0 V / stop 6.25 V, and EN divider standby current about 20 µA (was about 100 µA).
  - WEBENCH itself needs a TI login and wasn't run; TI's published reference design plus the loop model stand in for it.
- **Switchover when car power drops:** VSYS is held by the P-FET body diode at VBAT − 0.6 V for roughly 0.3 ms until V5 collapses and the FET turns on. ~324 µF on VBAT_MDM rides through it.
- **USB-only bench power** also powers the modem, the same as v3.3 (USB_5V → EXT_PWR). A laptop port may not sustain LTE TX peaks, so use 12 V or the battery for modem tests.
- **Strapping:** GPIO12 floating (3.3 V flash). GPIO0/2 pulled high through SD_DATA0 10K. GPIO15 pulled high (boot log enabled, as v3.3). GPIO5 pulled high.
- **Always-on extras vs v3.3:** PWR LED ~0.3 mA, R/O LED ~1.3 mA while in read-only, NTC divider ~0.3 mA (V5 only), TPS54360 Iq ~150 µA. Small next to the ESP32 + modem, but measure the sleep current on the prototype.

## Routing status (2026-12-02)

- Freerouting 2.6.0 run with a 15 min budget: 0 unrouted, 0 violations. Then: GND stitching vias (`tools/stitch.py`, 376 vias), fixes (`fixups.py`), GND island vias (`island_vias.py`), and D16 removal (see below).
- KiCad DRC with `--schematic-parity`: **0 errors, 0 unconnected, parity OK**. The ~280 warnings are silkscreen-only.
- **D16 removed.** It was the SP0504 on microSD DAT1/2/3. In 1-bit SDMMC mode those lines reach only the socket and their pull-ups, never the ESP32, and no legal GND connection existed at its location. D15 still protects CLK/CMD/DAT0/CD.
- **Fan option added:** J11 JST XH 2-pin, high-side AO3401A from +3V3, off by default. `egpio output 6 0` = on, `6 1` = off. JP8 makes it always-on.
- **Process note:** `board.Save()` also rewrites `OVMS-Lite.kicad_pro`. Always run `tools/set_rules.py` before DRC, export or fab output. Never load a board copy under a different filename for routing: it gets default rules.

## Open items before fab

1. Real OBD-II male connector drawing → replace the placeholder footprint (pin positions, pegs, board-edge offset).
2. LCSC/MPN for every line, then BOM + CPL for PCBWay.
3. ~~TPS54360 compensation~~: done, see above. TPS62130 output filter re-done (1.0 µH, FSW = GND / 2.5 MHz, 2×150 µF tant + 2×22 µF): see README 'Before ordering' item 7.
3a. **Slide switch SW3: resolved (2026-12-03).** The legends match the datasheet direction (slider at pin 1 / +3V3 = R/O; at pin 3 / GND = R/W).
   - The C&K PCM12SMTR is obsolete / last-time-buy (DigiKey LTB 2026-05-08). The primary part is now the **E-Switch EG1215AA** (in production); the PCM12SMTR is the alternate.
   - EG1215 datasheet layout: signal pads 0.70×1.50 at −2.25 / +0.75 / +2.25, y −1.75; locating holes Ø0.90 at ±1.50; mounting pads 1.00×0.80 at ±3.65, ±1.05. KiCad `SW_SPDT_PCM12` matches within 0.05 mm, so there is no footprint change.
   - Switching: POS.1 (slider at the pin-1 end) closes 1–2, the same as the PCM12.
   - Ratings: 25 mA @ 24 VDC against < 2 mA in this circuit. Operating range −20…70 °C (storage −40…85 °C). The PCM12 is rated −40…85 °C operating.
   - LCSC stock for EG1215AA is low (C3664642). Check PCBWay's sourcing; if needed, fit the PCM12SMTR (LCSC C221841) on the same footprint.
4. Route, then DRC, then Gerbers.
5. Firmware settings when the board runs on battery: the 12 V reading drops to 0 when the car's 12 V is gone, so check the `power` / 12 V alert settings.
6. Size: 120 mm protruding from the OBD socket. Check knee clearance at the Smart 453 OBD location.
7. Smart 453 HV contactor-counter warning: bench-test first and keep the switch in read-only.


## Car-battery cut-off (added 2026-12-03)

- **Sense:** 1 M / 110 k from OBD_12V_F (ratio 10.09), 100 nF filter. Upstream of SS310 and of the firmware ADC divider, so the reading OVMS reports is unaffected.
- **Set point:** REF3025 (2.5 V, ±0.2 %) → 27.4 k + 10 k 11-turn trimmer (RV1) + 24.9 k → 3.3 k → comparator IN+ (TP3). 1 M hysteresis from the push-pull output.
- **Comparator:** TLV7031 (315 nA, push-pull, from +3V3). Its output goes through 1 k to a 2N7002 (100 k gate pull-down), which pulls BUCK_EN low.
- **Behaviour:**
  - Cut-off = 10.1 × V(TP3), measured while on car power (divider 1 M / 110 k).
  - Reconnect is about 0.6 V higher.
  - Range is about 9.9–13.9 V.
  - Accuracy is about ±2 %: 1 % resistors, 0.2 % reference, comparator offset.
- **Fail-safe:** with +3V3 down, the gate pull-down keeps Q7 off, so the buck can always start from the car.
- **No Li-Po fitted:** the board would hiccup below the set point, so JP10 (gate to GND) disables the cut-off.
- **Charging:** below the cut-off the TP4056 has no input (V5 is off), so the Li-Po discharges until the car recovers by the hysteresis margin, for example while driving. USB-C charging still works at any time.

## Input fuse rating (BOM, 2026-12-03)

F1 is the LUTE 1812L110/48QR: 1.1 A hold, **48 V** maximum. No 1812 PTC with 1.1 A hold and a 60 V rating is in LCSC stock, and the 60 V 1812 parts only reach 0.5 A hold, which would trip in a hot car while the modem transmits and the Li-Po charges.

The SMBJ33CA starts conducting at 36.7 V and clamps at about 53 V at full pulse current. A PTC is only stressed at its rated voltage once it has tripped, and a centrally suppressed load dump in a modern car stays below about 35–40 V, so the risk is low. For a fully 60 V-rated input, change the footprint to a larger (2920-size) PTC with 1.1 A hold and a 60 V rating.

## Jumper headers and C6 placement (2026-12-03)

- **JP1–JP10 changed from solder pads to 2.54 mm 1×2 pin headers** (XFCN PZ254V-11-02P) at the user's request. Ten long-handle shunts (XKB X2541-A1NIB) are supplied loose and all jumpers ship open. JP1–JP6 sit in a row above the OBD plug; JP7 is beside it; JP8, JP9 and JP10 are near the fan header, the expansion header and RV1.
- **Pre-existing defect fixed:** C6, the TPS54360 type-II compensation capacitor on BUCK_CC, had been placed about 80 mm from U1 by the original auto-packer, with a long inner-layer trace on a high-impedance node. It is now 1.8 mm from R8, next to U1, and BUCK_CC is re-routed short.

## External review (2026-12-08)

A second agent reviewed the files. Each point was checked against the board and the datasheets:

| # | Review point | Finding | Action |
|---|---|---|---|
| 1 | SW3 R/O and R/W legends swapped | **Not an error.** The C&K PCM12 contact diagram is drawn to the real pin spacing (1–2 = 3.0 mm, 2–3 = 1.5 mm): the slider at the pin-1 end joins 1–2, and moving it 1.5 mm toward pin 3 joins 2–3. On the board, pin 1 = +3V3 (read-only) is at y 75.25 and the R/O legend is beyond it at y 72.36; pin 3 = GND (read/write) is at y 79.75 and the R/W legend is at y 82.45. EG1215AA: same land and direction. | Added a first-board check: the R/O LED and `egpio input` port 9 read the switch node directly. |
| 2 | Backup only solid near full charge; no low-battery cut-off | **Valid as a limit.** At 100 % duty, VBAT_MDM ≈ cell − ~0.15 Ω × I. LTE stays above 3.4 V down to a cell of ~3.7 V; 2G/3G bursts need ~3.8 V. No board UVLO, so the pack's protection circuit is the last line of defence. | **Fixed (owner chose to add it):** U21 TLV7031 compares VSYS (R105 56k / R106 150k, R107 470k hysteresis, C71 100 nF) with the 2.5 V CUT_REF and drives EN of U3 and U4: off < 3.33 V, on > 3.73 V. U19/U20 moved from +3V3 to VSYS so the car cut-off stays active when +3V3 is off (otherwise the two cut-offs would oscillate). Off-state drain ~0.1 mA. All-basic-library resistors; TLV7031 shares the existing BOM line. |
| 3 | Read-only enforced only at the transceivers; firmware can go bus-off | **Valid.** With Rs forced high, any frame the firmware sends fails as a bit error, and the controller can reach bus-off. The car is unaffected. Polled values don't arrive in R/O. | README: listen-mode guidance, what to expect, and a bench check. |
| 4 | VBAT_MDM is 0.6 mm traces, not a pour | **Mostly not an error.** There is a VBAT_MDM zone on In2: the main island is 983 mm² and joins the buck-side via (53.1, 62.1) to the C42/C43 and module-side vias. The 0.6 mm tracks are short tails from vias to pads (about 85 mm in total across all layers). Three small fill fragments near the buck are tied in by tracks. | README first-board check: scope VBAT_MDM at the bottom of TX bursts. |
| 5 | Fan header marked 3.7 V but fed from +3V3 | **Error, fixed.** Q6 switches +3V3. | J11 value and silkscreen are now "FAN 3.3V"; README asks for a 3.3 V fan ≤ 150 mA. |

Also fixed while checking: the README called the battery socket J1 (the expansion header); it is **J10**.
