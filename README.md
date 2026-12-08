# OVMS-Lite

A compact, self-manufacturable **Open Vehicle Monitoring System (OVMS) v3.3-compatible** module that plugs straight
into a car's **OBD-II port** and runs the **stock OVMS firmware**: no firmware changes, no DB9/DA26 cable.
Designed in **KiCad 10** for assembly by **PCBWay**, primarily for the **Smart ForFour EQ (453)**, but usable on any
vehicle OVMS supports.

| | |
|---|---|
| Status | **Rev A: schematic and layout complete and routed; not yet fabricated.** See [Before ordering](#before-ordering) |
| Board | 61 × 120 mm, 4 layers (F.Cu / In1 GND plane / In2 signals + modem supply plane / B.Cu), 1.6 mm, parts on both sides |
| Checks | ERC 0 · DRC 0 errors / 0 warnings · 0 unconnected · schematic↔PCB parity 0 issues |
| Firmware | stock OVMS v3 (tested against source tag **3.3.006**; default GPIO map, HW base 3.1+) |

![Top](docs/images/render_top.png)

## Features

- **ESP32-WROVER-E-N16R8**: 16 MB flash + 8 MB PSRAM, which the stock build requires. Wi-Fi/BT PCB antenna at the board end, with a copper keep-out on every layer.
- **SIMCom SIM7600G-H**: LTE Cat-4 + GNSS. MAIN / AUX / GNSS on U.FL, active-GNSS antenna bias, nano-SIM.
- **3 CAN buses**, wired exactly as OVMS v3.3:
  - CAN1: ESP32 TWAI + SN65HVD233, on OBD pins 6/14.
  - CAN2 and CAN3: MCP2515 @16 MHz + SN65HVD233. They can be routed to OBD pins 3/11 and 12/13 by jumper headers (open by default).
  - 120 Ω terminations on jumper headers (open by default), as on v3.3 (R35–R37 / J4–J6). NUP2105L ESD on each bus.
- **All configuration jumpers are 2.54 mm pin headers** with removable shunts. Ten long-handle shunts ship loose with the boards, and every jumper ships **open**:

  | Jumper | Fit a shunt to… | Default |
  |---|---|---|
  | JP1 / JP2 / JP3 | terminate CAN1 / CAN2 / CAN3 with 120 Ω (bench or end-of-bus only, **never in a car**) | open |
  | JP4 / JP5 | connect CAN2 H / L to OBD pins 3 / 11 | open |
  | JP6 / JP7 | connect CAN3 H / L to OBD pins 12 / 13 | open |
  | JP8 | run the fan output always on | open |
  | JP9 | connect the (unfitted) Li-Po sense divider to EXP_1 | open |
  | JP10 | disable the car-battery cut-off (fit when running without a Li-Po) | open |

  Leave every jumper open for the Smart 453, which uses CAN1 on OBD pins 6/14.
- **Hardware READ-ONLY / READ-WRITE slide switch** on the board edge:
  - Slide toward the **R/O** legend for read-only, toward **R/W** for read-write. The legends follow the C&K PCM12 datasheet: the slider at the pin-1 end closes 1–2 (+3V3), at the pin-3 end closes 2–3 (GND).
  - In read-only, 74LVC1G32 OR gates force every transceiver's `Rs` pin high. That's the same receive-only standby the firmware uses for listen mode, so nothing can transmit (not even ACK bits), whatever the firmware does.
  - It fails safe to read-only (100 kΩ pull-up). The amber **R/O** LED shows the mode.
  - Firmware can read the switch on expander port 9: `egpio input`.
  - **The switch blocks transmission only at the transceivers. The firmware doesn't know about it.** If the vehicle module starts a bus in active mode and tries to send (OBD/UDS polling, wake-up or keep-alive frames, commands), each frame fails at the CAN controller as a bit error. The ESP32/MCP2515 then counts up errors and can go **bus-off**, so OVMS logs CAN errors and may stop receiving on that bus until it recovers. **The car never sees any of this**, because nothing reaches the wires.
    - With the switch on R/O, start buses in listen mode where you have the choice (e.g. `can can1 start listen 500000` for manual logging), and expect only **broadcast** data: polled values (some SOH and cell data) don't arrive.
    - On the Smart 453, check `can can1 status` on the bench to see whether the error counters climb. If they do, that is the read-only switch working, not a fault.
- **Backup battery:** a 1S Li-Po (3.7 V, e.g. 5000 mAh) on a **JST-PH 2.0** socket keeps the module running when the car's 12 V is gone.
  - TP4056 charger at 600 mA, which charges only between about 3 °C and 45 °C (board NTC).
  - P-FET load-sharing: switchover is automatic.
  - Both bucks run at 100 % duty on battery, so on the Li-Po the modem rail is the cell voltage minus about 0.15 Ω × load current (pack, P-FET, buck switch, inductor). The SIM7600 needs ≥ 3.4 V at its pins. **LTE (≤ ~1 A peaks) stays reliable down to a cell voltage of about 3.7 V; 2G/3G fallback (up to 2 A bursts) about 3.8 V.** Below that the modem can drop out during transmit bursts while the ESP32 keeps running. In practice, plan on roughly the top half of the pack's capacity for full modem service.
  - **Low-battery cut-off (protects the Li-Po):** comparator U21 watches VSYS against the 2.5 V reference and switches off both the modem and 3.3 V regulators when VSYS falls below **3.33 V**. The board then draws only about 0.1 mA from the cell. It restarts only when VSYS rises above **3.73 V**: a cut cell rests at about 3.5 V, so in practice the board stays off until car 12 V or USB-C returns (VSYS ≈ 4.6 V) and the Li-Po starts recharging.
    - A 100 nF filter (~4 ms) stops modem transmit bursts from tripping it.
    - A Li-Po connected on its own below 3.73 V won't start the board: plug in USB-C or the car.
    - A pack with its own protection circuit (PCM) is still recommended as a backstop.
  - **Charges from USB-C too:** plug any USB-C charger into the side port (with or without the car) and the Li-Po charges at 600 mA; a full 5000 mAh charge takes about 9 h. The board runs normally from USB at the same time.
  - **The battery socket is J10 (JST-PH): pin 1 = + and pin 2 = −.** Check the polarity of your battery lead before plugging it in.
- **Adjustable car-battery cut-off** (protects the 12 V battery):
  - A comparator (TLV7031 + REF3025) watches the car battery. Below the set point it switches the TPS54360 off, so the whole board runs from the Li-Po and the car supplies only about 55 µA.
  - The firmware still reads and reports the car battery voltage the whole time: the ADC divider is upstream of the cut-off.
  - **Set with the 11-turn trimmer RV1:** with the car healthy, measure test point **TP3 "CUT SET"** to GND. **Cut-off voltage = 10.1 × TP3**; for example, 1.090 V means switch to the Li-Po below 11.0 V.
  - Range is about 9.9–13.9 V. The board returns to car power about 0.55–0.8 V above the cut-off (hysteresis; it scales with the Li-Po voltage).
  - The cut-off's reference and comparator run from VSYS, so they keep holding the board off even after the low-battery cut-off has turned the 3.3 V rail off.
  - **Fit a shunt on JP10** to disable the cut-off (needed if you run without a Li-Po, otherwise the board restarts in a loop when the car is below the set point).
  - The TPS54360's own UVLO (stop 6.25 V) stays as a backstop.
- **microSD** (1-bit SDMMC, same pins as v3.3) and **USB-C console/programming** (CP2102N with DTR/RTS auto-reset) side by side on the left edge.
- **Optional 3.3 V fan output**, normally unused: JST-XH 2-pin header switched from the +3V3 rail by a P-FET, off by default. Use a 3.3 V fan drawing 150 mA or less (it shares the ESP32's 3.3 V regulator).
  - `egpio output 6 0` turns it on and `egpio output 6 1` turns it off.
  - A shunt on JP8 makes it always-on.
- **6 × M3 mounting holes** (plated, GND), two either side of the OBD plug.

## OBD-II plug pinout (J9)

J9 is a male J1962 plug: the module plugs straight into the car's OBD socket. Standard SAE J1962 pin functions are listed alongside what OVMS-Lite connects to each pin.

| OBD pin | J1962 standard use | OVMS-Lite connection | Default |
|---|---|---|---|
| 1 | Manufacturer discretionary | not connected | — |
| 2 | SAE J1850 bus + | not connected | — |
| 3 | Manufacturer discretionary (some cars: 2nd CAN high) | CAN2_H, via **JP4** | open |
| 4 | Chassis ground | **GND** | always |
| 5 | Signal ground | **GND** | always |
| 6 | CAN high (ISO 15765-4) | **CAN1_H** (ESP32 TWAI + SN65HVD233). On the Smart 453 this is the main diagnostic bus at 500 kbit/s. | always |
| 7 | K-line (ISO 9141 / 14230) | not connected (OVMS v3 has no K-line) | — |
| 8 | Manufacturer discretionary | not connected | — |
| 9 | Manufacturer discretionary | not connected | — |
| 10 | SAE J1850 bus − | not connected | — |
| 11 | Manufacturer discretionary (some cars: 2nd CAN low) | CAN2_L, via **JP5** | open |
| 12 | Manufacturer discretionary (some cars: 3rd CAN high) | CAN3_H, via **JP6** | open |
| 13 | Manufacturer discretionary (some cars: 3rd CAN low) | CAN3_L, via **JP7** | open |
| 14 | CAN low (ISO 15765-4) | **CAN1_L** | always |
| 15 | L-line (ISO 9141 / 14230) | not connected | — |
| 16 | Battery + (unswitched 12 V) | **Power input:** PTC fuse → TVS → reverse diode → 12 V→5 V converter. Also the car-battery voltage that OVMS reads and reports (ADC), and the cut-off sense. | always |

**Physical layout on the board:**
- The silkscreen marks pins **1, 8, 9 and 16** at the ends of the two rows of tails.
- **Pins 1–8** are the row nearer the plug housing, and **pins 9–16** are the row further from it. Pin *n* sits directly behind pin *n*+8.
- Seen from the top of the board with the plug pointing off the board edge, **pins 1 and 9 are at the left** and **8 and 16 at the right**.
- That's the same as viewing the plug's rear face with the latch up, where the moulded numbers read 16 … 9 from left to right.

**Check before soldering:** with a meter, confirm that the right-hand tail of the outer row is pin 16 (+12 V), and that pins 4/5 are ground on your connector.

To use a car's second or third CAN bus, find which OBD pins it uses, fit shunts on the matching jumpers (JP4/JP5 for CAN2, JP6/JP7 for CAN3), then enable that bus in the OVMS vehicle settings. The stock firmware addresses them as `can2` and `can3`.

## Block diagram

```
OBD-II pin16 12V ─ PTC 1.1A/48V ─ TVS SMBJ33CA ─ SS310 ─ TPS54360 (60V) ─► V5 (5.0V) ◄─ SS34 ◄─ USB-C VBUS
                                   ├─ 500k/100k ─► ADC_IN (GPIO36, firmware factor12v 195.7)
                                   └─ 1M/111k ─► TLV7031 vs RV1 set point (REF3025) ─► 2N7002 pulls TPS54360 EN low below cut-off
V5 ─► TP4056 charger ─► VBAT (1S Li-Po, JST-PH)
V5 ─ SS54 ─┐
VBAT ─ AO3401A (on when V5 absent) ─┴─► VSYS ─┬─ TPS62130 (3 A) ─► VBAT_MDM 3.94 V ─► SIM7600G-H (2×150 µF tant + 2×22 µF, 1 µF, 5V TVS)
                                             └─ TLV62569 (2 A) ─► +3V3 ─► ESP32, CAN, MAX7317, SD, logic
ESP32 ─ SPI ─┬─ MCP2515 #1 (CAN2) ─ SN65HVD233        ESP32 TWAI ─ SN65HVD233 (CAN1, OBD 6/14)
             ├─ MCP2515 #2 (CAN3) ─ SN65HVD233        each Rs = (firmware control) OR (READ-ONLY switch)
             └─ MAX7317 I/O expander (MDM_EN, CAN1_EN, MDM_DTR, EGPIO 3..8)
ESP32 UART1 (GPIO13/4) ─ TXS0104E (3.3↔1.8 V) ─ SIM7600G-H UART + DTR
```

## Firmware compatibility (stock OVMS)

Every firmware-visible connection was checked automatically against `ovms_peripherals.h` (`tools/verify_fw.py`, 40/40):

| ESP32 GPIO | Function | ESP32 GPIO | Function |
|---|---|---|---|
| 18 / 19 / 23 | VSPI CLK / MISO / MOSI | 14 / 15 / 2 | SD CLK / CMD / D0 |
| 5 / 34 | CAN2 (MCP2515 #1) CS / INT | 39 | SD card detect |
| 27 / 35 | CAN3 (MCP2515 #2) CS / INT | 25 / 26 | CAN1 TWAI TX / RX |
| 21 | MAX7317 CS (+ MISO buffer OE) | 13 / 4 | modem UART RX / TX (via TXS0104E) |
| 36 | 12 V sense (500k/100k) | 0 (+2) | BOOT button / auto-reset (IO0 tied to IO2 as on v3.3) |
| 1 / 3 | console TXD0 / RXD0 (CP2102N) | 12, 16, 17 | unconnected (strap / PSRAM) |

MAX7317 ports: **P0** modem power-key, **P1** SW_CTL (spare), **P2** CAN1 transceiver Rs, **P3** modem DTR,
**P4–P8** EGPIO 3–7 (expansion header J1), **P9** read-only switch sense (expansion header J1 is not fitted).

## Verification

| Check | Tool | Result |
|---|---|---|
| Stock-firmware interface (every pin in `ovms_peripherals.h`) | `tools/verify_fw.py` (incl. 3 car cut-off + 3 low-battery cut-off checks) | 46/46 |
| Component-level vs OVMS v3.3 mainboard + modem schematics (values and connections) | `tools/verify_v33.py` | 64/64 |
| SIM7600G-H symbol vs Hardware Design V1.08 Table 3, and pad usage rules | `tools/verify_sim7600.py` | 135/135 pads, no rule violations |
| SIM7600G-H footprint vs datasheet Fig 4 (overlay of all 135 pads) | `tools/gen_sim7600_fp.py`, `fp_overlay_check.py` | all pads coincide |
| Symbol pin ↔ footprint pad numbering | `tools/audit_fp.py` | OK. This check found and fixed the S8050 TO-92/SOT-23 trap |
| KiCad ERC / DRC / schematic parity | `kicad-cli` | 0 / 0 / 0 |

Deliberate differences from v3.3 are listed in [docs/design_review.md](docs/design_review.md):
- OBD plug instead of DB9.
- Merged modem board.
- New power path with battery backup.
- Read-only gates and the fan output.
- No SW_12V.
- D16 (ESD on unused SD DAT1-3) removed.
- 5 V TVS, 1 µF and USB_BOOT/VDD_1V8 test pads added on the modem per the SIM7600 datasheet.

## Repository layout

```
OVMS-Lite.kicad_pro / .kicad_sch / .kicad_pcb   KiCad 10 project (root sheet + 6 sub-sheets)
Power / MCU / CAN / Modem / Storage_USB / Connectors .kicad_sch
OVMS_Lite.kicad_sym, OVMS_Lite.pretty/           project libraries (SIM7600G-H, MAX7317, ESP32-WROVER-E, Jiatel CR-PG001 OBD plug; old OBD placeholder kept for reference)
sym-lib-table, fp-lib-table                      project-local library tables (${KIPRJMOD})
freerouting.rules                                keeps In1 (GND plane) free of tracks during autorouting
fab/                                             PCBWay package: BOM, CPL, Gerber+drill zip (tools/make_fab.py)
docs/
  OVMS-Lite_schematic.pdf                        full schematic
  images/                                        PCB renders and layer plots
  verified_findings.md                           facts extracted and verified from OVMS source + v3.3 schematics
  design_review.md                               requirement-by-requirement review, deviations, open items
  original_brief.md                              the original project brief (historical)
  context/                                       hand-over notes: project_notes.md, session_log.md (decisions, traps,
                                                 exact rebuild/route commands), decoded OVMS v3.3 schematic text
  reports/                                       final KiCad ERC / DRC reports for rev A
tools/                                           Python generators and checkers (see below)
```

## Regenerating / modifying the design

The schematic is **generated**. Edit `tools/design.py` (the netlist source of truth), not the `.kicad_sch` files.

```powershell
cd tools
python gen_sch.py                                    # design.py -> hierarchical schematic
cd ..
kicad-cli sch erc OVMS-Lite.kicad_sch
kicad-cli sch export netlist --format kicadsexpr -o OVMS-Lite.net OVMS-Lite.kicad_sch
python tools/verify_fw.py; python tools/verify_v33.py; python tools/verify_sim7600.py; python tools/audit_fp.py
```

Board scripts run with KiCad's bundled Python (`C:\Program Files\KiCad\10.0\bin\python.exe`):
- **Rebuild from scratch:** `gen_pcb.py` builds the board and placement, then `set_rules.py`, `route.py export`, Freerouting with `-dr freerouting.rules`, `route.py import`, `stitch.py`, `fixups.py`, `island_vias.py`, `silk_tidy.py`, then `sync_paths.py`.
- **Small edits to the routed board:** `add_parts.py`, `link_pad.py`, `tp_place.py` and `sync_paths.py`.

> pcbnew's `board.Save()` also rewrites `OVMS-Lite.kicad_pro` with the loaded board's rules. Run `python tools/set_rules.py` before any DRC or export.

## Before ordering

1. **OBD-II connector:** J9 is the **Jiatel CR-PG001** right-angle male J1962 (PCB-mount, 2 × 8 tails at 4.00 mm pitch, rows 3.00 mm apart, Ø1.35 mm holes), built from its drawing rev C. The plug shroud overhangs the board edge by design. **Before soldering, check with a meter that the outer-row tail at the +x end is pin 16 (+12 V)** and the inner-row tail beside it is pin 8.
2. **BOM / CPL / Gerbers for PCBWay are in [`fab/`](fab/)** (regenerate with `tools/make_fab.py`): `OVMS-Lite_BOM.csv`, `OVMS-Lite_CPL.csv`, `OVMS-Lite_gerbers.zip`, plus `OVMS-Lite_loose_items.csv` (not uploaded; see below).
   - **Jumper shunts:** these are listed separately in `fab/OVMS-Lite_loose_items.csv` (10 per board, XKB X2541-A1NIB, LCSC C2938578). PCBWay's uploader rejects BOM rows with no placement, so add them to the order as a remark: *"Please also supply 10 × LCSC C2938578 jumper shunts per board, loose in the bag, not fitted."*
   - 225 placed parts in 103 BOM lines; every BOM designator is in the CPL and vice versa. 96 parts are on the top side and 129 on the bottom, so the order is **double-sided assembly**.
   - **Through-hole parts:** J9 (OBD plug), J11 (fan header) and the ten jumper headers JP1–JP10.
   - **100 lines have LCSC numbers.** Each one was checked against the LCSC catalogue on 2026-12-03: the manufacturer part, package and ratings all match. The sourcing table is `tools/bom_sources.py`.
   - **Not on LCSC (PCBWay sources or you consign):** SIM7600G-H LCC module (not the -PCIE card), MAX7317AEE+T, and the Jiatel CR-PG001 OBD plug (through-hole).
   - **Nano-SIM J2** is GCT **SIM8060-6-1-14-00-A** (C2943124). This is the card-detect-switch, tape-and-reel version of the -6-0-14-00 footprint: same body and PCB layout per the GCT drawing, and its switch only shorts GND to GND here. **Do not accept an auto-matched different nano-SIM holder** (e.g. "NANOSIM-6P-H135"): its land pattern is different.
   - **U.FL J3–J5:** if the assembler shows C88374 with no stock, pick an in-stock U.FL-compatible (IPEX MHF I, 2 × 2 mm) receptacle, such as TE 1909763-1 (C392444) or BAT Wireless BWIPX-1-001E (C496552). They use the same land pattern.
   - **Low LCSC stock:** Bourns SRP7028A-8R2M (L1). The alternate is listed in the BOM notes.
   - **Tactile switches SW1/SW2/SW4:** C&K KMR241GLFS (C221682). It's the same KMR2 body and land as the KMR221GLFS, with a firmer 4 N press, and was swapped in because JLC was short of the original.
   - **MAX7317 (U6) and SIM7600G-H (U16):** order through the assembler's global sourcing. Check that the SIM7600 match is the **LCC solder module "SIM7600G-H"**, not "SIM7600G-H-PCIE" or "-M2".
   - **Substitutions forced by stock:**
     - F1 is 1812L110/48QR (1.1 A, **48 V**). No 1812 1.1 A/60 V part is stocked; 60 V 1812 parts only reach 0.5 A hold.
     - R102 is 110 K, so the cut-off is 10.1 × TP3.
     - C42/C43 are 150 µF **10 V** tantalum (better derating than 6.3 V).
     - SW3 is the C&K PCM12SMTR, which is in stock (the EG1215AA is the alternate).
     - L2 is the Sunlord WPN4020H1R0MT (4×4 mm).
   - The excluded items are test pads, mounting holes, and the DNP parts J1, J6, C52–C55, R95, R96 and C65.
   - **CPL coordinates** are in mm from the board's lower-left corner, with +Y up and KiCad rotation. Ask PCBWay to check polarity and rotation against the silkscreen and Gerbers, as they normally do.
3. ~~TPS54360 compensation~~ **done (2026-12-03).** The 12 V → 5 V stage now uses the values from TI's own datasheet design example (SLVSBB4G §8.2: 8.5–60 V in, 5 V / 3.5 A, 600 kHz), which is the same power stage: 8.2 µH, 13.0 k / 6.8 nF / 39 pF, UVLO 523 k / 84.5 k (start 8 V, stop 6.25 V). Loop model (`tools/tps54360_loop.py`): phase margin ≥ 69°, crossover 14–35 kHz over 0.1–3 A load, 40–100 µF output capacitance and the unknown slope-compensation Q.
   *Slide switch:* ~~PCM12SMTR obsolete~~ **resolved.** SW3 is now the in-production **E-Switch EG1215AA**, with the C&K PCM12SMTR (EOL) as the approved alternate. Both use the same land pattern (verified against both datasheets within 0.05 mm) and the same switching direction (slider at the pin-1 end closes 1–2 = R/O). No layout change.
4. Check the battery pack polarity against the JST-PH socket (pin 1 = +, marked on the silkscreen).
5. Check the fit at the car's OBD socket: the board protrudes about 120 mm.
6. Set the car-battery cut-off (RV1, read at TP3: 10.1 × TP3 = cut-off volts) before leaving it in the car. With no Li-Po fitted, fit a shunt on JP10.
7. **TPS62130 (modem supply) filter, fixed 2026-12-03:** 1.0 µH (Coilcraft XAL4020-102ME), FSW tied to GND (2.5 MHz), 2 × 150 µF tantalum + 2 × 22 µF ceramic, about 324 µF effective. That puts the LC corner at about 8.8 kHz, inside TI's stable region (SLVA463 Table 1: ≥ ~7 kHz), while still meeting SIMCom's ≥ 300 µF bulk. The previous 2.2 µH with ~464 µF (about 5 kHz) was in TI's unstable region.

## Using it in a car

- **Smart 453 warning (from the OVMS docs):** third-party OBD devices may corrupt the HV battery contactor cycle counter, which can leave the car undriveable and may void the HV battery warranty. **Bench-test on a CAN simulator or another vehicle first, and keep the switch in READ-ONLY.** Firmware 3.3.006+ can monitor it (`xsq hvcycles`).
- The firmware's 12 V reading (`ADC_IN`) keeps following the car battery when the cut-off has moved the board onto the Li-Po. It only reads 0 if the car's 12 V is physically gone (unplugged). The stock 12 V alert works unchanged.
- **Optional Li-Po voltage sense (not fitted):** R95/R96 (100 k/100 k) and C65 divide VBAT onto `BAT_SENSE`. Closing JP9 routes it to expansion pin EXP_1 for a future firmware or plug-in. Stock firmware ignores it.
- Measure the sleep current on the prototype before leaving it plugged in long term.

### First-board bring-up checks
1. **Read-only switch:** before connecting to any car, check that the amber **R/O** LED is on with the slider at the **R/O** legend and off at **R/W**. Also check `egpio input` port 9 (1 = read-only). The legends follow the datasheet contact diagram (slider at pin 1 closes 1–2 = +3V3 = read-only), and the LED and port 9 read the switch node directly, so they confirm it on the real part.
2. **Modem supply:** scope VBAT_MDM at C42/C43 while the modem registers and sends data, once on car power and once on the Li-Po. It should stay ≥ 3.4 V at the bottom of every burst. VBAT_MDM is a ~980 mm² In2 pour from the TPS62130 to the modem, with short 0.6 mm tails to the module pads and capacitors.
3. **Cut-off:** set RV1 (10.1 × TP3), then lower a bench supply through the set point and check that the board moves to the Li-Po and back with about 0.6 V hysteresis.

## References (not redistributed here)

- OVMS v3 firmware and v3.3 hardware schematics: <https://github.com/openvehicles/Open-Vehicle-Monitoring-System-3> (`vehicle/hardware/v3.3/`)
- OVMS user guide (Smart ED/EQ 453 page): <https://docs.openvehicles.com/>
- SIMCom *SIM7600G(-H)_SIM7600NA(-H) Hardware Design V1.08* (from SIMCom / your module supplier; marked confidential, so not included)
- Espressif *ESP32-WROVER-E & ESP32-WROVER-IE Datasheet* v2.4: <https://documentation.espressif.com/esp32-wrover-e_esp32-wrover-ie_datasheet_en.pdf>
