"""OVMS-Lite circuit description (single source of truth).

Every component: ref, lib_id, value, footprint, {pin_number: net}, extra fields.
Unlisted pins get a no-connect flag automatically.
Firmware-visible wiring copied from OVMS v3.3 (see docs/verified_findings.md).
"""
COMPONENTS = []
SHEETS = ['Power', 'MCU', 'CAN', 'Modem', 'Storage_USB', 'Connectors']

R0603 = 'Resistor_SMD:R_0603_1608Metric'
C0603 = 'Capacitor_SMD:C_0603_1608Metric'
C0805 = 'Capacitor_SMD:C_0805_2012Metric'
C1206 = 'Capacitor_SMD:C_1206_3216Metric'
C1210 = 'Capacitor_SMD:C_1210_3225Metric'
LED0603 = 'LED_SMD:LED_0603_1608Metric'
SOT23 = 'Package_TO_SOT_SMD:SOT-23'
SOT235 = 'Package_TO_SOT_SMD:SOT-23-5'
SOT236 = 'Package_TO_SOT_SMD:SOT-23-6'

_sheet = ['Power']


def sheet(name):
    _sheet[0] = name


def part(ref, lib, value, fp, nets, **kw):
    COMPONENTS.append(dict(ref=ref, lib=lib, value=value, fp=fp, nets={str(k): v for k, v in nets.items()},
                           sheet=_sheet[0], fields=kw))


def R(ref, val, a, b, fp=R0603, **kw):
    part(ref, 'Device:R', val, fp, {1: a, 2: b}, **kw)


def C(ref, val, a, b, fp=C0603, **kw):
    part(ref, 'Device:C', val, fp, {1: a, 2: b}, **kw)


def CP(ref, val, plus, minus, fp, **kw):
    part(ref, 'Device:C_Polarized', val, fp, {1: plus, 2: minus}, **kw)


def LED(ref, val, anode, cathode, **kw):
    part(ref, 'Device:LED', val, LED0603, {2: anode, 1: cathode}, **kw)


def DS(ref, val, anode, cathode, fp, **kw):
    part(ref, 'Device:D_Schottky', val, fp, {2: anode, 1: cathode}, **kw)


def L(ref, val, a, b, fp, **kw):
    part(ref, 'Device:L', val, fp, {1: a, 2: b}, **kw)


def FLAG(ref, net):
    part(ref, 'power:PWR_FLAG', 'PWR_FLAG', '', {1: net})


# =====================================================================================
sheet('Power')
# ---- 12 V input from OBD pin 16: fuse -> TVS -> reverse diode -> 60 V buck to 5 V
# PTC 1.1 A hold. Ideally rated above the TVS clamp (~53 V), but no 1812 1.1 A/60 V part is stocked (2026-12): the
# 48 V LUTE 1812L110/48QR is used (see bom_sources.py / design review). 60 V 1812 parts only reach 0.5 A hold.
part('F1', 'Device:Polyfuse', 'PTC 1.1A/48V', 'Fuse:Fuse_1812_4532Metric', {1: 'OBD_12V', 2: 'OBD_12V_F'})
part('D1', 'Device:D_TVS', 'SMBJ33CA', 'Diode_SMD:D_SMB', {1: 'OBD_12V_F', 2: 'GND'}, LCSC='C113993')
DS('D2', 'SS310 (100V 3A)', 'OBD_12V_F', 'VIN_PROT', 'Diode_SMD:D_SMA', LCSC='C22452')
C('C1', '2.2uF/100V', 'VIN_PROT', 'GND', C1210, LCSC='C162223')
C('C2', '2.2uF/100V', 'VIN_PROT', 'GND', C1210, LCSC='C162223')
C('C3', '100nF/100V', 'VIN_PROT', 'GND', C0603, LCSC='C14663')
# 12 V sense for firmware (ADC1_CH0 / GPIO36); OVMS v3.3 values R29/R30/C30 -> factor12v 195.7
R('R1', '500K', 'OBD_12V_F', 'ADC_IN', LCSC='C25850')
R('R2', '100K', 'ADC_IN', 'GND', LCSC='C25803')
C('C4', '100nF', 'ADC_IN', 'GND', LCSC='C14663')
# TPS54360 buck 12 V -> 5.0 V / 3.5 A, 600 kHz
part('U1', 'Regulator_Switching:TPS54360DDA', 'TPS54360DDA', 'Package_SO:TI_SO-PowerPAD-8_ThermalVias',
     {1: 'BUCK_BOOT', 2: 'VIN_PROT', 3: 'BUCK_EN', 4: 'BUCK_RT', 5: 'BUCK_FB', 6: 'BUCK_COMP', 7: 'GND', 8: 'BUCK_SW', 9: 'GND'}, LCSC='C93210')
# TPS54360 values below = TI datasheet SLVSBB4G sec 8.2 design example (8.5-60 V in, 5 V / 3.5 A, 600 kHz),
# which is this exact power stage. Loop checked with tools/tps54360_loop.py: PM >= 69 deg, fc 14-35 kHz.
R('R3', '523K', 'VIN_PROT', 'BUCK_EN')       # UVLO start 8.0 V / stop 6.25 V (TI eq. 40/41), ~20 uA standby
R('R4', '84.5K', 'BUCK_EN', 'GND')
R('R5', '162K', 'BUCK_RT', 'GND', LCSC='C22815')           # fsw ~600 kHz
C('C5', '100nF', 'BUCK_BOOT', 'BUCK_SW', LCSC='C14663')
DS('D3', 'SS56 (60V 5A)', 'GND', 'BUCK_SW', 'Diode_SMD:D_SMC', LCSC='C35722')  # catch diode
L('L1', '8.2uH Isat>=5.5A', 'BUCK_SW', 'V5', 'Inductor_SMD:L_Bourns_SRP7028A_7.3x6.6mm',
  MPN='Bourns SRP7028A-8R2M (or equiv 8.2uH, Isat >= 5.5 A, Irms >= 3.5 A, 7x7 mm)')   # TI: Lmin 7.3 uH @ 60 V in
R('R6', '53.6K', 'V5', 'BUCK_FB', LCSC='C23244')
R('R7', '10.2K', 'BUCK_FB', 'GND', LCSC='C25744')
R('R8', '13.0K', 'BUCK_COMP', 'BUCK_CC')   # type-II comp per TI example (fco target 23.9 kHz)
C('C6', '6.8nF', 'BUCK_CC', 'GND')
C('C7', '39pF', 'BUCK_COMP', 'GND')
C('C8', '47uF/10V', 'V5', 'GND', C1210, LCSC='C96123')
C('C9', '47uF/10V', 'V5', 'GND', C1210, LCSC='C96123')
C('C10', '100nF', 'V5', 'GND', LCSC='C14663')
# USB-C VBUS can also power the board (bench / flashing)
DS('D4', 'SS34', 'USB_VBUS', 'V5', 'Diode_SMD:D_SMA', LCSC='C8678')
# ---- Li-ion charger (TP4056, 600 mA via PROG 2K) with board-temperature NTC (charge only 3..45 C)
part('U2', 'Battery_Management:TP4056-42-ESOP8', 'TP4056', 'Package_SO:SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm',
     {1: 'CHG_TEMP', 2: 'CHG_PROG', 3: 'GND', 4: 'V5', 5: 'VBAT', 6: 'CHG_STDBY', 7: 'CHG_CHRG', 8: 'V5', 9: 'GND'}, LCSC='C16581')
R('R9', '2K', 'CHG_PROG', 'GND', LCSC='C22975')
R('R10', '6.2K', 'V5', 'CHG_TEMP', LCSC='C4260')
part('TH1', 'Device:Thermistor_NTC', '10K B3950', 'Resistor_SMD:R_0603_1608Metric', {1: 'CHG_TEMP', 2: 'GND'}, LCSC='C77131')
C('C11', '10uF', 'V5', 'GND', C0805, LCSC='C15850')
C('C12', '10uF', 'VBAT', 'GND', C0805, LCSC='C15850')
LED('D5', 'RED CHG', 'CHG_LED_A', 'CHG_CHRG', LCSC='C2286')
R('R11', '1K', 'V5', 'CHG_LED_A', LCSC='C21190')
LED('D6', 'GREEN FULL', 'STB_LED_A', 'CHG_STDBY', LCSC='C72043')
R('R12', '1K', 'V5', 'STB_LED_A', LCSC='C21190')
# ---- load sharing: VSYS from V5 (Schottky) or battery (P-FET, on when V5 absent)
DS('D7', 'SS54', 'V5', 'VSYS', 'Diode_SMD:D_SMA', LCSC='C22452')
part('Q1', 'Transistor_FET:AO3401A', 'AO3401A', SOT23, {1: 'V5', 2: 'VSYS', 3: 'VBAT'}, LCSC='C15127')
R('R13', '100K', 'V5', 'GND', LCSC='C25803')
C('C13', '22uF', 'VSYS', 'GND', C0805, LCSC='C45783')
# ---- modem supply: TPS62130 3 A buck, 3.94 V; 100 % duty on battery -> VBAT_MDM follows cell
part('U3', 'Regulator_Switching:TPS62130', 'TPS62130RGT', 'Package_DFN_QFN:VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias',
     {1: 'MDM_SW', 4: None, 5: 'MDM_FB', 6: 'GND', 7: 'GND', 8: 'GND', 9: 'MDM_SS', 10: 'VSYS', 13: 'LV_EN', 14: 'VBAT_MDM', 17: 'GND'})
# TPS62130 output filter (datasheet SLVSAG7 Table 9-2 + TI app note SLVA463 Table 1): the LC corner must stay above
# ~7 kHz. Modem bulk (SIMCom: >= 300 uF) + 2x22 uF ceramic = ~324 uF effective -> 1.0 uH gives 8.8 kHz (stable without
# Cff; 2.2 uH would give ~5 kHz = TI 'unstable' region). 1 uH requires FSW = Low (2.5 MHz) -> pin 7 to GND.
L('L2', '1.0uH Isat>=4A', 'MDM_SW', 'VBAT_MDM', 'Inductor_SMD:L_Coilcraft_XAL4020-XXX', MPN='Coilcraft XAL4020-102ME (or equiv 1.0uH, Isat >= 4 A)')
R('R14', '200K', 'VBAT_MDM', 'MDM_FB', LCSC='C25811')
R('R15', '51K', 'MDM_FB', 'GND', LCSC='C23196')
C('C14', '3.3nF', 'MDM_SS', 'GND', LCSC='C1613')
C('C15', '10uF', 'VSYS', 'GND', C0805, LCSC='C15850')
C('C16', '22uF', 'VBAT_MDM', 'GND', C0805, LCSC='C45783')
C('C17', '22uF', 'VBAT_MDM', 'GND', C0805, LCSC='C45783')
# ---- 3.3 V: TLV62569 2 A buck, 100 % duty
part('U4', 'Regulator_Switching:TLV62569DBV', 'TLV62569DBV', SOT235,
     {1: 'LV_EN', 2: 'GND', 3: 'V3_SW', 4: 'VSYS', 5: 'V3_FB'}, LCSC='C141836')
L('L3', '2.2uH 3A', 'V3_SW', '+3V3', 'Inductor_SMD:L_Coilcraft_XAL4020-XXX', LCSC='C408412')
R('R16', '100K', '+3V3', 'V3_FB', LCSC='C25803')
R('R17', '22.1K', 'V3_FB', 'GND', LCSC='C25981')
C('C18', '10uF', 'VSYS', 'GND', C0805, LCSC='C15850')
C('C19', '22uF', '+3V3', 'GND', C0805, LCSC='C45783')
LED('D8', 'GREEN PWR', 'PWR_LED_A', 'GND', LCSC='C72043')
R('R18', '4.7K', '+3V3', 'PWR_LED_A', LCSC='C23162')
# ---- optional 3.3 V cooling fan (use a 3.3 V-rated fan, <= 150 mA; a '3.7 V' fan runs slower) (precaution, normally unused): JST XH 2-pin, high-side P-FET from +3V3.
# Off by default (MAX7317 ports power up released -> gate pulled to +3V3). Firmware: "egpio output 6 0" = ON,
# "egpio output 6 1" = OFF (EGPIO_5 = MAX7317 P6). JP8 bridges the switch for always-on.
part('J11', 'Connector_Generic:Conn_01x02', 'FAN 3.3V (JST XH)', 'Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical',
     {1: 'FAN_PWR', 2: 'GND'}, MPN='JST B2B-XH-A')
part('Q6', 'Transistor_FET:AO3401A', 'AO3401A', SOT23, {1: 'FAN_G', 2: '+3V3', 3: 'FAN_PWR'})
R('R93', '10K', '+3V3', 'FAN_G')
R('R94', '100R', 'EGPIO_5', 'FAN_G')
DS('D18', 'B5819W', 'GND', 'FAN_PWR', 'Diode_SMD:D_SOD-123')     # flyback across the fan
C('C63', '10uF', 'FAN_PWR', 'GND', C0805)
part('JP8', 'Jumper:Jumper_2_Open', 'FAN ALWAYS ON', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {1: '+3V3', 2: 'FAN_PWR'})
# ---- adjustable car-battery cut-off ("switch to Li-ion below X V"). The comparator watches the car battery
# (OBD_12V_F, same tap as the firmware ADC) and, below the set point, turns Q7 on which pulls BUCK_EN low: the
# TPS54360 stops, V5 collapses and Q1 load-shares the whole board onto the Li-ion. The firmware keeps reading
# the car battery (ADC_IN is upstream). Car drain while cut off ~55 uA. Set point by multi-turn trimmer RV1:
#   cut-off (falling)  = 10.1 x V(TP3 'CUT SET', measured while running from the car)
#   reconnect (rising) = cut-off + ~0.55 V hysteresis.  RV1 range: TP3 ~0.98..1.38 V -> ~9.9..13.9 V.
# Q7 gate has a pull-down so an unpowered comparator never blocks start-up. JP10 closed = cut-off disabled.
# U19/U20 run from VSYS (not +3V3) so the cut-off keeps holding the TPS54360 off while the Li-Po low-battery
# cut-off below has switched +3V3 off (otherwise the two would oscillate). Hysteresis is now ~0.55-0.8 V, since
# CUT_OUT high = VSYS = Li-Po voltage; the cut-off point itself (CUT_OUT low, TP3 reading) is unchanged.
part('U19', 'Reference_Voltage:REF3025', 'REF3025 2.5V', SOT23, {1: 'VSYS', 2: 'CUT_REF', 3: 'GND'}, MPN='TI REF3025AIDBZR')
C('C66', '100nF', 'VSYS', 'GND')
C('C67', '100nF', 'CUT_REF', 'GND')
R('R97', '27.4K', 'CUT_REF', 'CUT_PH')
part('RV1', 'Device:R_Potentiometer_Trim', '10K 11-turn CUT-OFF ADJ', 'Potentiometer_SMD:Potentiometer_Bourns_3224W_Vertical',
     {1: 'CUT_PH', 2: 'CUT_WIPER', 3: 'CUT_PL'}, MPN='Bourns 3224W-1-103E')
R('R98', '24.9K', 'CUT_PL', 'GND')
R('R99', '3.3K', 'CUT_WIPER', 'CUT_SET')   # + ~15 k trimmer Thevenin -> ~0.6 V hysteresis
R('R100', '1M', 'CUT_SET', 'CUT_OUT')            # hysteresis
R('R101', '1M', 'OBD_12V_F', 'CUT_SENSE')        # car-battery divider, ratio 10.09 (111K not stocked)
R('R102', '110K', 'CUT_SENSE', 'GND')
C('C68', '100nF', 'CUT_SENSE', 'GND')
part('U20', 'Comparator:TLV7031DBV', 'TLV7031DBV', SOT235,
     {1: 'CUT_OUT', 2: 'GND', 3: 'CUT_SET', 4: 'CUT_SENSE', 5: 'VSYS'}, MPN='TI TLV7031DBVR')
C('C69', '100nF', 'VSYS', 'GND')
R('R103', '1K', 'CUT_OUT', 'CUT_G')
R('R104', '100K', 'CUT_G', 'GND')
part('Q7', 'Transistor_FET:2N7002', '2N7002', SOT23, {1: 'CUT_G', 2: 'GND', 3: 'BUCK_EN'}, LCSC='C8545')
part('JP10', 'Jumper:Jumper_2_Open', 'CUT-OFF DISABLE', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {1: 'CUT_G', 2: 'GND'})
part('TP3', 'Connector:TestPoint', 'CUT SET x10', 'TestPoint:TestPoint_Pad_D1.0mm', {1: 'CUT_SET'})
# ---- Li-Po low-battery cut-off (UVLO, added 2026-12-08 after external review). U21 compares VSYS (divided) with
# the 2.5 V CUT_REF and drives EN of both bucks (U3 modem, U4 3.3 V) directly (push-pull, no pull-up needed).
#   off  when VSYS falls below 2.5*(1 + (56k||470k)/150k)   = 3.33 V  (running: LV_EN high = VSYS)
#   on   when VSYS rises above 2.5*(1 + 56k/(150k||470k))   = 3.73 V  (cut: LV_EN low)
# A cell cut at 3.33 V under load rests at ~3.5 V, so the board stays off until car 12 V or USB-C returns
# (VSYS ~4.6 V). On car/USB power VSYS is always above the threshold. C71 (tau ~4 ms) ignores TX-burst dips.
# Off-state drain from the Li-Po: ~17 uA divider + REF3025/RV1 chain (~85 uA) + comparators (<1 uA).
part('U21', 'Comparator:TLV7031DBV', 'TLV7031DBV', SOT235,
     {1: 'LV_EN', 2: 'GND', 3: 'LV_SENSE', 4: 'CUT_REF', 5: 'VSYS'}, MPN='TI TLV7031DBVR')
C('C70', '100nF', 'VSYS', 'GND')
R('R105', '56K', 'VSYS', 'LV_SENSE')
R('R106', '150K', 'LV_SENSE', 'GND')
R('R107', '470K', 'LV_SENSE', 'LV_EN')            # hysteresis
C('C71', '100nF', 'LV_SENSE', 'GND')
for i, n in enumerate(['GND', 'OBD_12V', 'OBD_12V_F', 'VIN_PROT', 'V5', 'VSYS', 'VBAT_MDM', '+3V3']):
    FLAG('#FLG%02d' % (i + 1), n)

# =====================================================================================
sheet('MCU')
part('U5', 'RF_Module:ESP32-WROOM-32E', 'ESP32-WROVER-E-N16R8', 'OVMS_Lite:ESP32-WROVER-E', {
    '[1,15,38,39]': 'GND', 2: '+3V3', 3: 'ESP_EN', 4: 'ADC_IN', 5: 'SD_DET', 6: 'SP_INT1', 7: 'SP_INT2', 8: 'EXP_1', 9: 'EXP_2',
    10: 'CAN_TXD', 11: 'CAN_RXD', 12: 'SP_CS2', 13: 'SD_CLK', 16: 'MDM_TXD', 23: 'SD_CMD',
    24: 'SD_DATA0', 25: 'SD_DATA0',  # IO2 and IO0 tied, exactly as OVMS v3.3 U5 pins 24/25
    26: 'MDM_RXD', 29: 'SP_CS1', 30: 'SP_CLK', 31: 'SP_MISO', 33: 'SP_CS3', 34: 'CSL_TXD', 35: 'CSL_RXD',
    37: 'SP_MOSI'}, LCSC='C2934560',
    Note='WROVER-E: 16MB flash + 8MB PSRAM required (stock fw 16MB partition, SPIRAM on); pins 27/28 NC (PSRAM)')
C('C20', '10uF', '+3V3', 'GND', C0805, LCSC='C15850')
C('C21', '100nF', '+3V3', 'GND', LCSC='C14663')
C('C22', '100nF', '+3V3', 'GND', LCSC='C14663')
# EN: R26 12K / C24 1uF, reset button S1 via 470R (+10pF)
R('R19', '12K', '+3V3', 'ESP_EN', LCSC='C22790')
C('C23', '1uF', 'ESP_EN', 'GND', LCSC='C15849')
R('R20', '470R', 'ESP_EN', 'RST_SW', LCSC='C23179')
part('SW1', 'Switch:SW_Push', 'RESET', 'Button_Switch_SMD:SW_Push_1P1T_NO_CK_KMR2', {1: 'RST_SW', 2: 'GND'}, LCSC='C72443')
C('C24', '10pF', 'RST_SW', 'GND', LCSC='C1634')
# BOOT (IO0+IO2) via 470R (+10pF)
R('R21', '470R', 'SD_DATA0', 'BOOT_SW', LCSC='C23179')
part('SW2', 'Switch:SW_Push', 'BOOT', 'Button_Switch_SMD:SW_Push_1P1T_NO_CK_KMR2', {1: 'BOOT_SW', 2: 'GND'}, LCSC='C72443')
C('C25', '10pF', 'BOOT_SW', 'GND', LCSC='C1634')
# auto-reset from CP2102N DTR/RTS (Q1/Q2 S8050 + 12K in v3.3)
# NOTE: KiCad's S8050 symbol is TO-92 (E-B-C). SOT-23 S8050 (J3Y) is 1=B 2=E 3=C -> use Q_NPN_BEC.
part('Q2', 'Transistor_BJT:Q_NPN_BEC', 'S8050', SOT23, {1: 'Q2_B', 2: 'CSL_RTS', 3: 'ESP_EN'}, MPN='S8050 (SOT-23, J3Y)')
R('R22', '12K', 'CSL_DTR', 'Q2_B', LCSC='C22790')
part('Q3', 'Transistor_BJT:Q_NPN_BEC', 'S8050', SOT23, {1: 'Q3_B', 2: 'CSL_DTR', 3: 'SD_DATA0'}, MPN='S8050 (SOT-23, J3Y)')
R('R23', '12K', 'CSL_RTS', 'Q3_B', LCSC='C22790')
# MAX7317 SPI I/O expander (CS = GPIO21), DOUT gated onto MISO by 74AHC1G125
part('U6', 'OVMS_Lite:MAX7317AEE', 'MAX7317AEE', 'Package_SO:QSOP-16_3.9x4.9mm_P0.635mm', {
    1: 'SP_CLK', 2: 'SP_CS3', 3: 'MDM_EN', 4: 'SW_CTL', 5: 'EGPIO_1', 6: 'EGPIO_2', 7: 'EGPIO_3', 8: 'GND',
    9: 'EGPIO_4', 10: 'EGPIO_5', 11: 'EGPIO_6', 12: 'EGPIO_7', 13: 'EGPIO_8', 14: 'MAX_DOUT', 15: 'SP_MOSI', 16: '+3V3'}, LCSC='C2654186')
C('C26', '100nF', '+3V3', 'GND', LCSC='C14663')
for r, n in [('R24', 'SP_CS3'), ('R25', 'MDM_EN'), ('R26', 'SW_CTL'), ('R27', 'EGPIO_1'), ('R28', 'EGPIO_2')]:
    R(r, '10K', '+3V3', n, LCSC='C25804')
part('U7', '74xGxx:74AHC1G125', '74AHC1G125', SOT235, {1: 'SP_CS3', 2: 'MAX_DOUT', 3: 'GND', 4: 'SP_MISO', 5: '+3V3'}, LCSC='C7484')
C('C27', '100nF', '+3V3', 'GND', LCSC='C14663')
# expansion pads (unpopulated header): EXP_1/2 = GPIO32/33, EGPIO_3/4
part('J1', 'Connector_Generic:Conn_01x09', 'EXPANSION', 'Connector_PinHeader_2.54mm:PinHeader_1x09_P2.54mm_Vertical',
     {1: '+3V3', 2: 'EXP_1', 3: 'EXP_2', 4: 'EGPIO_3', 5: 'EGPIO_4', 6: 'EGPIO_5', 7: 'EGPIO_6', 8: 'EGPIO_7', 9: 'GND'}, DNP='yes')

# =====================================================================================
sheet('CAN')
# read-only switch: RO high = read-only (default via pull-up). OR gate forces each transceiver Rs high
# SW3: E-Switch EG1215AA (in production) on the PCM12 land pattern; C&K PCM12SMTR (EOL / last-time-buy) is the
# approved alternate. Both datasheets: slider at the pin-1 end closes 1-2, at the pin-3 end closes 2-3.
# EG1215 layout (pads 0.70x1.50 @ -2.25/+0.75/+2.25, holes D0.90 @ +-1.50, mount pads 1.0x0.8 @ +-3.65/+-1.05)
# matches KiCad SW_SPDT_PCM12 within 0.05 mm. Contact rating 25 mA @ 24 V (load here < 2 mA).
part('SW3', 'Switch:SW_SPDT', 'EG1215AA R/O-R/W', 'Button_Switch_SMD:SW_SPDT_PCM12', {1: '+3V3', 2: 'CAN_RO', 3: 'GND'},
     MPN='E-Switch EG1215AA (alt: C&K PCM12SMTR)')
R('R29', '100K', '+3V3', 'CAN_RO', LCSC='C25803')
R('R30', '10K', 'CAN_RO', 'EGPIO_8', LCSC='C25804')     # firmware can read switch: egpio input 9
LED('D9', 'AMBER R/O', 'CAN_RO', 'RO_LED_K', LCSC='C72038')
R('R31', '1K', 'RO_LED_K', 'GND', LCSC='C21190')
for n, (u, ctl, rs) in enumerate([('U8', 'EGPIO_1', 'CAN1_RS'), ('U9', 'CAN2_RS_CTL', 'CAN2_RS'), ('U10', 'CAN3_RS_CTL', 'CAN3_RS')]):
    part(u, '74xGxx:74LVC1G32', '74LVC1G32', SOT235, {1: ctl, 2: 'CAN_RO', 3: 'GND', 4: rs, 5: '+3V3'}, LCSC='C10237')
    C('C%d' % (28 + n), '100nF', '+3V3', 'GND', LCSC='C14663')
# CAN1: ESP32 TWAI on GPIO25/26, SN65HVD233
part('U11', 'Interface_CAN_LIN:SN65HVD233', 'SN65HVD233D', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
     {1: 'CAN_TXD', 2: 'GND', 3: '+3V3', 4: 'CAN_RXD', 6: 'CAN1_L', 7: 'CAN1_H', 8: 'CAN1_RS'}, LCSC='C16049')
C('C31', '100nF', '+3V3', 'GND', LCSC='C14663')
# CAN2 / CAN3: MCP2515 (16 MHz) + SN65HVD233, exactly as v3.3 page 4
cidx = 32
ridx = 32
for bus, mcp, xcvr, xtal, cs, intr in [(2, 'U12', 'U13', 'Y1', 'SP_CS1', 'SP_INT1'), (3, 'U14', 'U15', 'Y2', 'SP_CS2', 'SP_INT2')]:
    p = 'CAN%d_' % bus
    part(mcp, 'Interface_CAN_LIN:MCP2515-xSO', 'MCP2515-I/SO', 'Package_SO:SOIC-18W_7.5x11.6mm_P1.27mm', {
        1: p + 'TX', 2: p + 'RX', 4: p + 'RTS', 5: p + 'RTS', 6: p + 'RTS', 7: p + 'OSC2', 8: p + 'OSC1', 9: 'GND',
        10: p + 'RS_CTL', 11: p + 'RS_CTL', 12: intr, 13: 'SP_CLK', 14: 'SP_MOSI', 15: 'SP_MISO', 16: cs, 17: p + 'RST', 18: '+3V3'}, LCSC='C12368')
    part(xtal, 'Device:Crystal_GND24', '16MHz', 'Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm', {1: p + 'OSC1', 2: 'GND', 3: p + 'OSC2', 4: 'GND'}, LCSC='C13738')
    C('C%d' % cidx, '22pF', p + 'OSC1', 'GND', LCSC='C1653'); cidx += 1
    C('C%d' % cidx, '22pF', p + 'OSC2', 'GND', LCSC='C1653'); cidx += 1
    C('C%d' % cidx, '100nF', '+3V3', 'GND', LCSC='C14663'); cidx += 1
    R('R%d' % ridx, '100K', '+3V3', p + 'RTS', LCSC='C25803'); ridx += 1
    R('R%d' % ridx, '10K', '+3V3', cs, LCSC='C25804'); ridx += 1
    R('R%d' % ridx, '10K', '+3V3', p + 'RST', LCSC='C25804'); ridx += 1
    R('R%d' % ridx, '10K', '+3V3', p + 'RS_CTL', LCSC='C25804'); ridx += 1
    part(xcvr, 'Interface_CAN_LIN:SN65HVD233', 'SN65HVD233D', 'Package_SO:SOIC-8_3.9x4.9mm_P1.27mm',
         {1: p + 'TX', 2: 'GND', 3: '+3V3', 4: p + 'RX', 6: p + 'L', 7: p + 'H', 8: p + 'RS'}, LCSC='C16049')
    C('C%d' % cidx, '100nF', '+3V3', 'GND', LCSC='C14663'); cidx += 1
# termination (open by default) + bus ESD
for bus in (1, 2, 3):
    p = 'CAN%d_' % bus
    R('R%d' % (89 + bus), '120R', p + 'H', p + 'TERM', fp='Resistor_SMD:R_0805_2012Metric', LCSC='C17437')
    part('JP%d' % bus, 'Jumper:Jumper_2_Open', 'CAN%d 120R' % bus, 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {1: p + 'TERM', 2: p + 'L'})
    part('D%d' % (9 + bus), 'Power_Protection:NUP2105L', 'NUP2105L', SOT23, {1: p + 'H', 2: p + 'L', 3: 'GND'}, LCSC='C80227')

# =====================================================================================
sheet('Modem')
part('U16', 'OVMS_Lite:SIM7600G-H', 'SIM7600G-H', 'OVMS_Lite:SIM7600G-H', {
    1: 'GND', 3: 'MDM_PWRKEY', 11: 'MDM_USB_VBUS', 12: 'MDM_USB_DN', 13: 'MDM_USB_DP', 15: 'VDD_1V8',
    17: 'USIM_DATA', 18: 'USIM_RST', 19: 'USIM_CLK', 20: 'USIM_VDD', 38: 'VBAT_MDM', 39: 'VBAT_MDM',
    51: 'NETLIGHT', 54: 'FLIGHTMODE', 59: 'AUX_ANT', 62: 'VBAT_MDM', 63: 'VBAT_MDM', 68: 'MDM_RXD_1V8',
    71: 'MDM_TXD_1V8', 72: 'MDM_DTR_1V8', 79: 'GNSS_ANT', 82: 'MAIN_ANT', 85: 'MDM_USB_BOOT'}, LCSC='',
    Note='BOOT_CFG0 (85) must stay unconnected')
# 2x150 uF tantalum = 300 uF (SIMCom sec 3.1.1 >= 300 uF) while keeping the TPS62130 LC corner in TI's stable region
CP('C42', '150uF/10V', 'VBAT_MDM', 'GND', 'Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D', MPN='150uF 10V tantalum 7343 (low ESR)')
CP('C43', '150uF/10V', 'VBAT_MDM', 'GND', 'Capacitor_Tantalum_SMD:CP_EIA-7343-31_Kemet-D', MPN='150uF 10V tantalum 7343 (low ESR)')
C('C44', '100nF', 'VBAT_MDM', 'GND', LCSC='C14663')
C('C45', '33pF', 'VBAT_MDM', 'GND', LCSC='C1663')
C('C46', '10pF', 'VBAT_MDM', 'GND', LCSC='C1634')
C('C47', '100nF', 'VDD_1V8', 'GND', LCSC='C14663')
# SIM7600 Hardware Design V1.08 sec 3.1.1: 1 uF MLCC at the VBAT pads (Fig 6 'Cc') and a 5 V TVS (Table 7)
C('C64', '1uF', 'VBAT_MDM', 'GND')
part('D19', 'Device:D_TVS', 'ESD56151W05 (5V)', 'Diode_SMD:D_SOD-323', {1: 'VBAT_MDM', 2: 'GND'}, MPN='WILLSEMI ESD56151W05')
# Datasheet Table 3: "Do place 2 test points for debug" on USB_BOOT (85) and VDD_1V8 (USB download recovery).
# Pad only - USB_BOOT must NOT be pulled up at power-on.
part('TP1', 'Connector:TestPoint', 'MDM_USB_BOOT', 'TestPoint:TestPoint_Pad_D1.0mm', {1: 'MDM_USB_BOOT'})
part('TP2', 'Connector:TestPoint', 'VDD_1V8', 'TestPoint:TestPoint_Pad_D1.0mm', {1: 'VDD_1V8'})
# PWRKEY: MDM_EN (MAX7317 P0) -> 47K -> S8050, 47K B-E; button + 100nF on PWRKEY
part('Q4', 'Transistor_BJT:Q_NPN_BEC', 'S8050', SOT23, {1: 'Q4_B', 2: 'GND', 3: 'MDM_PWRKEY'}, MPN='S8050 (SOT-23, J3Y)')
R('R41', '47K', 'MDM_EN', 'Q4_B', LCSC='C25819')
R('R42', '47K', 'Q4_B', 'GND', LCSC='C25819')
C('C48', '100nF', 'MDM_PWRKEY', 'GND', LCSC='C14663')
part('SW4', 'Switch:SW_Push', 'MODEM PWR', 'Button_Switch_SMD:SW_Push_1P1T_NO_CK_KMR2', {1: 'MDM_PWRKEY', 2: 'GND'}, LCSC='C72443')
# NETLIGHT LED
part('Q5', 'Transistor_BJT:Q_NPN_BEC', 'S8050', SOT23, {1: 'Q5_B', 2: 'GND', 3: 'NET_LED_K'}, MPN='S8050 (SOT-23, J3Y)')
R('R43', '4.7K', 'NETLIGHT', 'Q5_B', LCSC='C23162')
R('R44', '47K', 'Q5_B', 'GND', LCSC='C25819')
LED('D13', 'BLUE NET', 'NET_LED_A', 'NET_LED_K', LCSC='C72041')
R('R45', '2K', 'VBAT_MDM', 'NET_LED_A', LCSC='C22975')
R('R46', '4.7K', 'VDD_1V8', 'FLIGHTMODE', LCSC='C23162')   # R18 in v3.3: flight mode off
# 1.8 V <-> 3.3 V UART/DTR (TXS0104E, OE = VDD_1V8 so it only runs when modem is on)
part('U17', 'Logic_LevelTranslator:TXS0104EPW', 'TXS0104EPW', 'Package_SO:TSSOP-14_4.4x5mm_P0.65mm', {
    1: 'VDD_1V8', 2: 'MDM_RXD_1V8', 3: 'MDM_TXD_1V8', 4: 'MDM_DTR_1V8', 7: 'GND', 8: 'VDD_1V8',
    13: 'MDM_RXD', 12: 'MDM_TXD', 11: 'EGPIO_2', 14: '+3V3'}, LCSC='C53434')
C('C49', '100nF', '+3V3', 'GND', LCSC='C14663')
# nano-SIM with 22R + ESD
part('J2', 'Connector:SIM_Card_Shielded', 'NANO SIM', 'Connector_Card:nanoSIM_GCT_SIM8060-6-0-14-00',
     {1: 'USIM_VDD', 2: 'SIM_RST', 3: 'SIM_CLK', 5: 'GND', 7: 'SIM_IO', 'SH': 'GND'}, MPN='GCT SIM8060-6-0-14-00')
R('R47', '22R', 'USIM_DATA', 'SIM_IO', LCSC='C23345')
R('R48', '22R', 'USIM_RST', 'SIM_RST', LCSC='C23345')
R('R49', '22R', 'USIM_CLK', 'SIM_CLK', LCSC='C23345')
C('C50', '100nF', 'USIM_VDD', 'GND', LCSC='C14663')
C('C51', '33pF', 'USIM_VDD', 'GND', LCSC='C1663')
part('D14', 'Power_Protection:SP0504BAHT', 'SP0504BAHTG', SOT235, {1: 'SIM_IO', 2: 'GND', 3: 'SIM_CLK', 4: 'SIM_RST', 5: 'USIM_VDD'}, LCSC='C7074')
# antennas: U.FL, pi-match 0R/NC (as v3.3); GNSS active-antenna bias from VBAT_MDM (10R + 47nH), 33pF DC block
for ant, (j, rs, ca, cb, sig) in {'MAIN': ('J3', 'R50', 'C52', 'C53', 'MAIN_ANT'), 'AUX': ('J4', 'R51', 'C54', 'C55', 'AUX_ANT')}.items():
    C(ca, 'NC', sig, 'GND', LCSC='', DNP='yes')
    R(rs, '0R', sig, ant + '_RF', LCSC='C21189')
    C(cb, 'NC', ant + '_RF', 'GND', LCSC='', DNP='yes')
    part(j, 'Connector:Conn_Coaxial', 'U.FL ' + ant, 'Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical', {1: ant + '_RF', 2: 'GND'}, LCSC='C88374')
R('R52', '0R', 'GNSS_ANT', 'GNSS_DC', LCSC='C21189')
C('C56', '33pF', 'GNSS_DC', 'GNSS_RF', LCSC='C1663')
L('L4', '47nH', 'GNSS_BIAS', 'GNSS_RF', 'Inductor_SMD:L_0603_1608Metric', LCSC='C1047')
R('R53', '10R', 'VBAT_MDM', 'GNSS_BIAS', LCSC='C22859')
part('J5', 'Connector:Conn_Coaxial', 'U.FL GNSS', 'Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical', {1: 'GNSS_RF', 2: 'GND'}, LCSC='C88374')
# modem USB for firmware updates (unpopulated)
part('J6', 'Connector_Generic:Conn_01x04', 'MODEM USB', 'Connector_PinHeader_1.27mm:PinHeader_1x04_P1.27mm_Vertical',
     {1: 'MDM_USB_VBUS', 2: 'MDM_USB_DN', 3: 'MDM_USB_DP', 4: 'GND'}, DNP='yes')

# =====================================================================================
sheet('Storage_USB')
# microSD, 1-bit SDMMC (CLK=14, CMD=15, D0=2), all lines pulled up 10K like v3.3
part('J7', 'Connector:Micro_SD_Card_Det_Hirose_DM3AT', 'microSD', 'Connector_Card:microSD_HC_Hirose_DM3AT-SF-PEJM5', {
    1: 'SD_DAT2', 2: 'SD_DAT3', 3: 'SD_CMD', 4: '+3V3', 5: 'SD_CLK', 6: 'GND', 7: 'SD_DATA0', 8: 'SD_DAT1',
    9: 'GND', 10: 'SD_DET', 'SH': 'GND'}, LCSC='C114218')
for i, n in enumerate(['SD_CMD', 'SD_CLK', 'SD_DATA0', 'SD_DET', 'SD_DAT1', 'SD_DAT3', 'SD_DAT2']):
    R('R%d' % (54 + i), '10K', '+3V3', n, LCSC='C25804')
C('C57', '10uF', '+3V3', 'GND', C0805, LCSC='C15850')
C('C58', '100nF', '+3V3', 'GND', LCSC='C14663')
part('D15', 'Power_Protection:SP0504BAHT', 'SP0504BAHTG', SOT235, {1: 'SD_CMD', 2: 'GND', 3: 'SD_CLK', 4: 'SD_DATA0', 5: 'SD_DET'}, LCSC='C7074')
# (D16 ESD on DAT1/2/3 removed in rev A layout: those lines only go to the socket + pull-ups, never to the ESP32
#  in 1-bit SDMMC mode, and there was no legal ground connection at its position.)
# USB-C console (CP2102N) - powered from VBUS only, like v3.3
part('J8', 'Connector:USB_C_Receptacle_USB2.0_16P', 'USB-C', 'Connector_USB:USB_C_Receptacle_HRO_TYPE-C-31-M-12', {
    'A1': 'GND', 'A4': 'USB_VBUS', 'A5': 'USB_CC1', 'A6': 'USB_DP', 'A7': 'USB_DN', 'B5': 'USB_CC2', 'B6': 'USB_DP', 'B7': 'USB_DN',
    'SH': 'GND'}, LCSC='C165948')
R('R61', '5.1K', 'USB_CC1', 'GND', LCSC='C23186')
R('R62', '5.1K', 'USB_CC2', 'GND', LCSC='C23186')
part('D17', 'Power_Protection:USBLC6-2SC6', 'USBLC6-2SC6', SOT236, {1: 'USB_DP', 2: 'GND', 3: 'USB_DN', 4: 'USB_DN', 5: 'USB_VBUS', 6: 'USB_DP'}, LCSC='C7519')
C('C59', '10uF', 'USB_VBUS', 'GND', C0805, LCSC='C15850')
part('U18', 'Interface_USB:CP2102N-Axx-xQFN24', 'CP2102N-A02-GQFN24', 'Package_DFN_QFN:QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm', {
    2: 'GND', 3: 'USB_DP', 4: 'USB_DN', 5: 'CP_VDD', 6: 'CP_VDD', 7: 'USB_VBUS', 8: 'CP_VBUS', 9: 'CP_RST',
    19: 'CSL_RTS', 20: 'CP_RXD', 21: 'CP_TXD', 23: 'CSL_DTR', 25: 'GND'}, LCSC='C964632')
R('R63', '22.1K', 'USB_VBUS', 'CP_VBUS', LCSC='C25981')
R('R64', '47.5K', 'CP_VBUS', 'GND', LCSC='C25896')
R('R65', '10K', 'CP_VDD', 'CP_RST', LCSC='C25804')
C('C60', '1uF', 'USB_VBUS', 'GND', LCSC='C15849')
C('C61', '1uF', 'CP_VDD', 'GND', LCSC='C15849')
C('C62', '100nF', 'CP_VDD', 'GND', LCSC='C14663')
R('R66', '470R', 'CP_TXD', 'CSL_TXD', LCSC='C23179')   # to ESP32 RXD0
R('R67', '12K', 'CSL_RXD', 'CP_RXD', LCSC='C22790')    # from ESP32 TXD0; 12K as v3.3 R25 (limits back-feed into unpowered CP2102N)
R('R68', '10K', '+3V3', 'CSL_TXD', LCSC='C25804')      # RXD0 idle-high when USB unplugged
FLAG('#FLG11', 'USB_VBUS')
FLAG('#FLG12', 'CP_VDD')

# =====================================================================================
sheet('Connectors')
# OBD-II male (SAE J1962): 16 = +12V permanent, 4 = chassis GND, 5 = signal GND, 6/14 = CAN1 (ISO 15765)
part('J9', 'Connector_Generic:Conn_01x16', 'OBD2 MALE (J1962)', 'OVMS_Lite:OBD2_Male_J1962_RA_Jiatel_CR-PG001', {
    3: 'OBD_P3', 4: 'GND', 5: 'GND', 6: 'CAN1_H', 11: 'OBD_P11', 12: 'OBD_P12', 13: 'OBD_P13', 14: 'CAN1_L', 16: 'OBD_12V'},
    MPN='Jiatel CR-PG001 (OBD-II male 90deg PCB, J1962)')
# Optional Li-Po voltage sense for future firmware/scripts (NOT used by stock OVMS): VBAT/2 -> GPIO32 (EXP_1, ADC1_CH4).
# Unpopulated by default and isolated by open JP9, so stock behaviour is identical to OVMS v3.3.
R('R95', '100K', 'VBAT', 'BAT_SENSE', DNP='yes')
R('R96', '100K', 'BAT_SENSE', 'GND', DNP='yes')
C('C65', '100nF', 'BAT_SENSE', 'GND', DNP='yes')
part('JP9', 'Jumper:Jumper_2_Open', 'BAT SENSE->IO32', 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {1: 'BAT_SENSE', 2: 'EXP_1'})
# optional routing of CAN2 / CAN3 to spare OBD pins (all open by default)
for jp, a, b in [('JP4', 'CAN2_H', 'OBD_P3'), ('JP5', 'CAN2_L', 'OBD_P11'), ('JP6', 'CAN3_H', 'OBD_P12'), ('JP7', 'CAN3_L', 'OBD_P13')]:
    part(jp, 'Jumper:Jumper_2_Open', jp + ' ' + a, 'Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical', {1: a, 2: b})
# 6x M3 mounting holes (plated, GND): two either side of the OBD plug, two mid-board, two near the top end
for i in range(1, 7):
    part('H%d' % i, 'Mechanical:MountingHole_Pad', 'M3', 'MountingHole:MountingHole_3.2mm_M3_Pad_Via', {1: 'GND'})
# backup battery: 1S LiPo 3.7 V 5000 mAh, JST-PH 2.0 (pin 1 = +, pin 2 = -) -- CHECK pack polarity!
part('J10', 'Connector_Generic:Conn_01x02', 'BATTERY 1S (JST-PH)', 'Connector_JST:JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal',
     {1: 'VBAT', 2: 'GND'}, LCSC='C295747')

# ---- sourcing (LCSC / manufacturer / MPN) for every fitted part, verified against the LCSC catalogue
import bom_sources as _bs
_missing = _bs.apply(COMPONENTS)
