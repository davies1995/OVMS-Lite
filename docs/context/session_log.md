# OVMS-Lite: design session log (2026-12-02)

A condensed record of how rev A was produced, the decisions taken, and the problems hit. Read this before changing the design.

## 1. Verification groundwork
- Searched the OVMS 3.3.006 source: `main/ovms_peripherals.h` holds the default GPIO map. This confirmed the brief's GPIO table, CAN2 = CS5/INT34, CAN3 = CS27/INT35, modem UART RX13/TX4, MAX7317 ports, and SDCARD 14/15/2/39.
- sdkconfig.default.hw31: 16 MB flash, PSRAM enabled, so an ESP32-WROVER-E-N16R8 is required.
- `vehicle_smarteq` registers CAN1 only (500 k, listen by default).
- v3.3 schematic PDFs are in the clone (`vehicle/hardware/v3.3`). Their text uses Identity-H fonts, so it was decoded with a stdlib parser (`tools/pdf_text_identity_h.py`). Pages were later rendered with PyMuPDF (`tools/pdf_render.py`) and checked visually. Findings:
  - CAN2/3 transceiver Rs is driven by the MCP2515 RX0BF+RX1BF pins (tied), with a 10 k pull-up. The firmware drives BFPCTRL (0x0C = active, 0x3C = listen).
  - LBK is NC; TXnRTS are tied to 100 k; CLKOUT is NC; RESET/CS have 10 k pull-ups.
  - Modem R18 4.7 k pulls FLIGHTMODE (pad 54) up, not BOOT_CFG0.
  - **IO0 and IO2/SD_DATA0 are tied** on v3.3 (wire-width segments with junctions), then 470R to the BOOT button.
  - The ADC divider is 500 k / 100 k + 100 nF (firmware factor12v default 195.7).
  - CP2102 serial: 470R on CP TXD → ESP RXD0 and **12 k** on ESP TXD0 → CP RXD.

## 2. SIM7600G-H footprint
- Built from Hardware Design V1.08: Fig 4 (land pattern, p23) and Fig 2 (pin assignment, p15).
- Fig 4 is Fig 2 rotated 90° CW, **not mirrored**. The 21-pad side, the "1 PIN" mark and the chamfered pad 120 all agree.
- Pads were measured from the embedded figure image (15.04 px/mm, scaled from the 4.0 mm centre pitch):
  - outer pads 0.6×2.0 on the module edge, 1.0 pitch;
  - inner ring 1.1×1.6 at ±12.0, 1.8 pitch;
  - 16 centre pads 3.1 mm at a 4.0 pitch (pad 120 chamfered);
  - 2.4 mm copper keep-out.
- Verified by overlaying all 135 pads on the figure and by a KiCad render. Script: `tools/gen_sim7600_fp.py`.
- The symbol was checked against Table 3 of V1.08: 0 mismatches (`tools/verify_sim7600.py`). V1.08 calls pad 85 "USB_BOOT"; V1.00 called it BOOT_CFG0.

## 3. Schematic generation
- `tools/design.py` is the single netlist source. `tools/gen_sch.py` emits a hierarchical KiCad 10 schematic: root + Power, MCU, CAN, Modem, Storage_USB and Connectors. Connections are made by labels on pin endpoints: global labels for multi-sheet nets, no-connect flags on unused pins.
- Symbol UUIDs are deterministic (uuid5 of the ref), so regenerating keeps the PCB linked.
- Library traps found:
  - **KiCad `Transistor_BJT:S8050` is TO-92 E-B-C numbering.** SOT-23 S8050 is 1 = B, 2 = E, 3 = C, so use `Q_NPN_BEC`. `tools/audit_fp.py` checks symbol/footprint pin consistency.
  - The KiCad 10 ESP32-WROOM-32E symbol uses the stacked pin number `[1,15,38,39]` for GND.
  - The WROVER-E land pattern is 19 pads per side (Espressif datasheet v2.4 Fig 15), not WROOM's 14/10/14; the pin numbering is the same. Custom footprint: `tools/gen_custom_parts.py`.
  - Generic SIM_Card has no shield pin, so use `SIM_Card_Shielded`.
- ERC exceptions handled by overriding embedded pin types: MCP2515 SO and RXnBF set to tri_state (shared MISO; tied RXnBF).

## 4. PCB
- `tools/gen_pcb.py` builds the board from the netlist with the pcbnew API. It has a FIXED placement table and auto-packs passives next to their signal anchor on both sides.
- Rules and net classes live in **`.kicad_pro`**, not the board, so `tools/set_rules.py` writes them:
  - PCBWay 4-layer minimums: 0.127 mm track/clearance, 0.2 mm drill, 0.45 mm via.
  - Classes: Default 0.2 mm; Power 0.6 mm; Rail3V3 0.35 mm; RF 0.35 mm with 0.3 mm clearance.
- In2 carries an L-shaped VBAT_MDM plane under the modem down to its buck. In1 is a solid GND plane. F/B have GND pours.
- Routing: Freerouting 2.6.0 with `freerouting.rules` (In1 off-limits) and a 15-minute `--router.job_timeout` gave 0 unrouted.
- Post-route steps:
  - `stitch.py`: GND stitching vias.
  - `fixups.py`: removes vias in rule areas and adds two short GND links.
  - `island_vias.py`: vias into GND islands.
  - `link_pad.py` / `tp_place.py`: single-connection fixes.
  - `clean_dangling.py`: removes dangling track stubs.
  - `silk_tidy.py`: tents vias, hides passive refs, places refs and functional labels.
  - `sync_paths.py`: links footprints to symbols; syncs DNP, BOM-exclusion and MPN fields.

## 5. Traps and lessons
- **`board.Save()` in pcbnew rewrites `OVMS-Lite.kicad_pro`** with whatever rules were loaded. Loading a *copy* of the board under another filename loads default rules, and the next save wipes the project rules. Always run `tools/set_rules.py` before DRC, export or routing. Never route a copy with a different name.
- Freerouting's own violation count reflects the rules in the DSN. If it reports hundreds of violations, the DSN was exported with wrong rules.
- Freerouting writes its output only at the end. Use `--router.job_timeout` so a stopped run still saves its best result.
- In KiCad 10 SWIG, `board.Remove()` of a PCB_TEXT then reusing the board can crash (access violation). Use `board.Delete()`.
- `kicad-cli pcb drc ... | Select-Object -First N` truncates the JSON report. Don't pipe-limit kicad-cli.
- PowerShell 5.1: inline Python with quotes/regex inside `-c` breaks. Write scripts to files. A here-string piped to `git commit -F -` doesn't work; use a message file.
- Packing parts by courtyard alone isn't enough: also check existing tracks and vias, and unplated holes block both sides.
- Placement must clear H1–H6, the ESP32 antenna keep-out (x 0–21, y 0–7.5 mm) and footprint rule areas (SIM7600 keep-out, nano-SIM).

## 5a. 2026-12-03 follow-up
- **TPS54360:** the datasheet design example (SLVSBB4G §8.2) is this exact stage. Rev A's compensation (31.6 k / 4.7 nF / 47 pF) gave crossover up to 73 kHz and 34° worst-case PM. Switched to TI's 13.0 k / 6.8 nF / 39 pF, 8.2 µH and UVLO 523 k / 84.5 k, which gives PM ≥ 69° (`tools/tps54360_loop.py`). Value-only changes, no re-route.
- **SW3 direction:** from the C&K PCM12 datasheet (supplied by the owner), POS.1 = slider at the terminal-1 end closes 1–2 and POS.2 = slider at the terminal-3 end closes 2–3. Pin 1 is +3V3, so the R/O legend goes at the pin-1 end and R/W at the pin-3 end. The R/W spot above H5 is tight, so `tools/sw3_rw_label.py` places it at a fixed spot verified by DRC. Run it after `silk_tidy.py`. The amber LED's label is now "R/O ON".
- PCM12SMTR is obsolete / LTB, so SW3 was changed to the **E-Switch EG1215AA** with the PCM12 as alternate. The EG1215 datasheet land pattern equals KiCad `SW_SPDT_PCM12` within 0.05 mm and has the same POS.1 = 1–2 direction, so there was no layout change. Trade-off: operating range −20…70 °C (PCM12: −40…85 °C).

## 6. Deviations from OVMS v3.3 (intentional)
- Merged mainboard + modem; direct OBD-II plug (placeholder footprint); no SW_12V/BTS452R.
- New power path with Li-Po backup; TPS62130 for the modem (3.94 V) instead of AOZ1280; TLV62569 for 3.3 V.
- Hardware read-only OR gates; fan output; six mounting holes; NUP2105L CAN ESD; USBLC6 on USB.
- D16 removed (no legal GND connection; it protected only SD DAT1–3, which never reach the ESP32 in 1-bit mode).
- FLIGHTMODE has no ESD diode (an internal-only line); the PWRKEY ESD diode is omitted.
- Added from the SIM7600 datasheet: 5 V TVS on VBAT, 1 µF at the VBAT pads, test pads on USB_BOOT and VDD_1V8.

## 7. Rebuild / verify / route commands
```powershell
# schematic + checks (normal python)
cd C:\home\claude\OVMS-Lite\tools; python gen_sch.py; cd ..
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" sch erc --format json -o erc.json OVMS-Lite.kicad_sch
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" sch export netlist --format kicadsexpr -o OVMS-Lite.net OVMS-Lite.kicad_sch
python tools\verify_fw.py; python tools\verify_v33.py; python tools\verify_sim7600.py; python tools\audit_fp.py

# keep the routed board in sync after schematic edits (KiCad python)
& "C:\Program Files\KiCad\10.0\bin\python.exe" tools\add_parts.py      # new parts only
& "C:\Program Files\KiCad\10.0\bin\python.exe" tools\sync_paths.py
python tools\set_rules.py
& "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe" pcb drc --schematic-parity --refill-zones --save-board --format json -o drc.json OVMS-Lite.kicad_pcb
python tools\drc_summary.py drc.json

# full re-route (e.g. after the OBD footprint change)
& "C:\Program Files\KiCad\10.0\bin\python.exe" tools\gen_pcb.py; python tools\set_rules.py
& "C:\Program Files\KiCad\10.0\bin\python.exe" tools\route.py export
& "C:\Program Files\Eclipse Adoptium\jdk-25.0.5.10002-hotspot\bin\java.exe" -jar "$env:USERPROFILE\.kicad-mcp\freerouting.jar" -de OVMS-Lite.dsn -do OVMS-Lite.ses -dr freerouting.rules -mp 80 --router.job_timeout=900 --gui.enabled=false
& "C:\Program Files\KiCad\10.0\bin\python.exe" tools\route.py import
#   then: stitch.py, fixups.py, island_vias.py, clean_dangling.py (loop with DRC), silk_tidy.py, sw3_rw_label.py,
#         sync_paths.py, set_rules.py, DRC
# buck loop check:  python tools\tps54360_loop.py
```

## 2026-12-03 — OBD connector, TPS62130 filter, adjustable car-battery cut-off

- **J9:** now a real part, the Jiatel CR-PG001 90° male J1962 (footprint generated by `gen_custom_parts.py obd_jiatel`). The connector rear face sits 2 mm inside the bottom edge and the shroud overhangs. **Verify pin 16 with a meter** before soldering.
- **TPS62130:** 1.0 µH XAL4020-102ME, FSW pin 7 to GND (2.5 MHz), 2 × 150 µF tantalum + 2 × 22 µF. LC corner about 8.8 kHz (TI-stable at ≥ ~7 kHz).
- **Li-Po sense (DNP):** R95/R96/C65 → BAT_SENSE, with JP9 linking it to EXP_1.
- **Cut-off:** U19 REF3025, U20 TLV7031, RV1 Bourns 3224W 10 k (11-turn), Q7 2N7002 on BUCK_EN, JP10 disable, TP3 set point.
  - Cut-off = 10 × V(TP3). Hysteresis about 0.6 V. Range 9.8–13.8 V.
  - The user asked for a trimmer instead of jumpers.
- **USB-C:** charges the Li-Po (VBUS → SS34 → V5 → TP4056); no change needed.
- **Routing:** incremental Freerouting with 39 nets to route, 9 min, 0 unrouted. `link_pad C58 2` fixed one GND island.
- **Results:** DRC 0 errors, 0 unconnected, 0 warnings; parity 0; ERC 0. verify_fw 43/43, verify_v33 64/64, verify_sim7600 OK.
- **Workflow:** `add_parts.py` takes about 10 min near dense routing because of the copper-clash search.
- **Backups (gitignored):** `OVMS-Lite.pre-cutoff.kicad_pcb`, `OVMS-Lite.pre-incroute3.kicad_pcb`.

## 2026-12-03 — BOM / CPL for PCBWay

- **Catalogue:** the JLCPCB/LCSC in-stock catalogue (cdfer, 606k parts) is cached at `~/.kicad-mcp/data/jlcparts_cache/cdfer.sqlite3`. The MCP's own db file was locked, so query the cache read-only with sqlite3.
- **Old LCSC numbers:** many were wrong, for example C162223 (a 3 pF capacitor, not 2.2 µF/100 V), the ESP32 entry (an ESP32-C3) and CP2102N (the QFN28 part).
- **New sourcing:** everything now lives in `tools/bom_sources.py`, keyed by (value, package) and applied at the end of `design.py`. `sync_paths.py` mirrors the LCSC, MFR and Note fields onto the footprints.
- **Fab package:** `tools/make_fab.py` writes `fab/` (BOM, CPL and Gerbers). That's 209 parts in 99 lines; 95 have LCSC numbers, all verified with 0 mismatches.
- **Not on LCSC:** SIM7600G-H LCC, MAX7317AEE+T, SIM8060-6-0-14-00, Jiatel CR-PG001.
- **Stock-driven changes:**
  - F1 → 1812L110/48QR (48 V).
  - R102 → 110K, so the cut-off is 10.1 × TP3.
  - C42/C43 → 10 V tantalum.
  - SW3 is sourced as the PCM12SMTR.
  - LEDs: green → Everlight yellow-green (Vf about 2 V, because the PWR LED runs from 3.3 V via 4.7k).
- **Checks:** DRC 0, parity 0, ERC 0, verify_fw 43/43, verify_v33 64/64.

## 2026-12-03 — jumper headers, C6 fix, fab refresh

- **JP1–JP10:** solder pads → 2.54 mm 1x2 headers (Jumper:Jumper_2_Open symbol, PinHeader_1x02_P2.54mm_Vertical, XFCN PZ254V-11-02P C492401).
  - Placed on top: JP1–JP6 in a row above J9, JP7 beside J9, JP8/JP9/JP10 near their circuits.
  - 10 loose XKB X2541-A1NIB shunts (C2938578) are on the BOM as an EXTRA line (`bom_sources.EXTRA`). All jumpers ship open.
- **Placement tooling:** through-hole parts on a routed board rarely find a copper-free spot.
  - New: `add_parts.py` options ALLOW_CLASH=1 and JP_GROUP=..., then `strip_for_change --clear-fp`, then re-route.
  - New: `purge_drc.py` loops deletion of dangling and edge-violating copper. `jp_order.py` orders the group left to right.
- **C6 (TPS54360 comp cap) defect fixed:** it was about 80 mm from U1 (auto-packer); now 1.8 mm from R8, and BUCK_CC is 2.1 mm.
- **Silkscreen:** `silk_tidy` no longer hides JP refs.
- **Results:** DRC 0 violations / 0 warnings / 0 unconnected, parity 0, ERC 0, verify_fw 43/43, verify_v33 64/64, SIM7600 OK.
- **Fab:** 219 parts, 100 lines plus the shunt line.
- **J9:** the user's Amazon right-angle J1962M plug photo matches the footprint orientation (16 at +x, the 9–16 row further back). Docs stay on the Jiatel CR-PG001.

## 2026-12-03 — assembler BOM matching fixes

- **Loose shunts:** moved out of the BOM into `fab/OVMS-Lite_loose_items.csv`, because PCBWay/JLC reject BOM designators that are not in the CPL.
- **J2:** GCT SIM8060-6-1-14-00-A (C2943124).
  - GCT drawing decoding: SIM8060-6-[switch 0/1]-14-00-[A = tape & reel], with one PCB layout for all variants.
  - The switch closes C5 to the shell (both GND).
- **SW1/SW2/SW4:** KMR221GLFS → KMR241GLFS (C221682), for JLC stock.
- **MAX7317 and SIM7600G-H LCC:** the owner will use global sourcing. Warned that the only LCSC-stocked SIM7600G-H is the -PCIE card.
- **README:** now has the full OBD J9 1–16 pin table.
- **project_notes.md:** brought up to date.

## 2026-12-08: external review checked
- SW3 legends: **correct.** The PCM12 contact diagram is drawn to pin spacing (1-2 = 3.0, 2-3 = 1.5 mm): slider at pin 1 closes 1-2. Board: pin 1 = +3V3 at y 75.25 with R/O at y 72.36; pin 3 = GND at y 79.75 with R/W at y 82.45.
- VBAT_MDM: there is an In2 pour (main island 983 mm²) from the buck-side via (53.1, 62.1) to the C42/C43 and modem vias. The 0.6 mm tracks are only tails.
- Fan: mislabelled 3.7 V while fed from +3V3. J11 value and silkscreen are now "FAN 3.3V". README asks for a fan ≤ 150 mA.
- README: the battery socket was called J1; it is J10. Added R/O firmware behaviour (bit errors / bus-off, listen mode, no polled data), backup-battery voltage limits, and first-board checks.
- Regenerated: ERC 0, DRC 0 / unconnected 0 / parity 0, verify_fw 43/43, verify_v33 64/64, fab outputs, images, schematic PDF.

## 2026-12-08: Li-Po low-battery cut-off (UVLO) added
- The owner chose to add it (cost about $0.40/board: the TLV7031 shares the existing BOM line, and the resistors are JLC basic parts, so there are no extended-part fees).
- U21 TLV7031: IN+ = VSYS via R105 56k / R106 150k, R107 470k hysteresis to OUT, C71 100 nF filter; IN- = CUT_REF (U19 2.5 V). OUT = LV_EN drives U3 pin 13 (TPS62130 EN) and U4 pin 1 (TLV62569 EN). Off < 3.33 V, on > 3.73 V.
- U19/U20 (and C66/C69) moved from +3V3 to VSYS so the car cut-off keeps Q7 on while the UVLO has +3V3 off; otherwise the two cut-offs would loop.
- Board: strip_for_change on the six re-netted pads, add_parts (U21 cluster near U4, ~5 min), three Freerouting passes (the Power class forces 0.6 mm VSYS tracks, so the long VSYS feed to the U19 group would not route). New `tools/astar_route.py` grid A* router routed it at 0.25 mm (26.8 mm, 1 via). silk_tidy + sw3_rw_label re-run.
- Results: DRC 0 / 0 unconnected / parity 0, ERC 0, verify_fw 46/46, verify_v33 64/64. BOM: 225 parts, 103 lines (96 top / 129 bottom).
