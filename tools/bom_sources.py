"""Sourcing for every fitted BOM line: (value, package) -> (LCSC #, manufacturer, MPN, note).
Every LCSC number here was checked on 2026-12-03 against the JLCPCB/LCSC in-stock catalogue (cdfer snapshot,
606k parts): manufacturer part, package and key ratings match the design. LCSC '' = not stocked by LCSC; PCBWay
must source it (DigiKey/Mouser) or it is consigned. Applied to design.COMPONENTS by apply() (called from design.py).
Package key: '0603'/'0805'/'1206'/'1210'/'1812' for chip parts, else the KiCad footprint name."""

S = {
    # ---------------- resistors 0603 1 % thick film (UNI-ROYAL 0603WAF where stocked)
    ('100R', '0603'): ('C22775', 'UNI-ROYAL', '0603WAF1000T5E', ''),
    ('0R', '0603'): ('C21189', 'UNI-ROYAL', '0603WAF0000T5E', ''),
    ('10R', '0603'): ('C22859', 'UNI-ROYAL', '0603WAF100JT5E', ''),
    ('22R', '0603'): ('C23345', 'UNI-ROYAL', '0603WAF220JT5E', ''),
    ('470R', '0603'): ('C23179', 'UNI-ROYAL', '0603WAF4700T5E', ''),
    ('1K', '0603'): ('C21190', 'UNI-ROYAL', '0603WAF1001T5E', ''),
    ('2K', '0603'): ('C22975', 'UNI-ROYAL', '0603WAF2001T5E', ''),
    ('3.3K', '0603'): ('C22978', 'UNI-ROYAL', '0603WAF3301T5E', ''),
    ('4.7K', '0603'): ('C23162', 'UNI-ROYAL', '0603WAF4701T5E', ''),
    ('5.1K', '0603'): ('C23186', 'UNI-ROYAL', '0603WAF5101T5E', ''),
    ('6.2K', '0603'): ('C4260', 'UNI-ROYAL', '0603WAF6201T5E', ''),
    ('10K', '0603'): ('C25804', 'UNI-ROYAL', '0603WAF1002T5E', ''),
    ('10.2K', '0603'): ('C2933125', 'FOJAN', 'FRC0603F1022TS', ''),
    ('12K', '0603'): ('C22790', 'UNI-ROYAL', '0603WAF1202T5E', ''),
    ('13.0K', '0603'): ('C22797', 'UNI-ROYAL', '0603WAF1302T5E', ''),
    ('22.1K', '0603'): ('C2960862', 'FOJAN', 'FRC0603F2212TS', ''),
    ('24.9K', '0603'): ('C25962', 'UNI-ROYAL', '0603WAF2492T5E', ''),
    ('27.4K', '0603'): ('C2933186', 'FOJAN', 'FRC0603F2742TS', ''),
    ('47K', '0603'): ('C25819', 'UNI-ROYAL', '0603WAF4702T5E', ''),
    ('47.5K', '0603'): ('C2933225', 'FOJAN', 'FRC0603F4752TS', ''),
    ('51K', '0603'): ('C23196', 'UNI-ROYAL', '0603WAF5102T5E', ''),
    ('53.6K', '0603'): ('C23074', 'UNI-ROYAL', '0603WAF5362T5E', ''),
    ('84.5K', '0603'): ('C23118', 'UNI-ROYAL', '0603WAF8452T5E', ''),
    ('100K', '0603'): ('C25803', 'UNI-ROYAL', '0603WAF1003T5E', ''),
    ('110K', '0603'): ('C25805', 'UNI-ROYAL', '0603WAF1103T5E', ''),
    ('162K', '0603'): ('C22815', 'UNI-ROYAL', '0603WAF1623T5E', ''),
    ('56K', '0603'): ('C23206', 'UNI-ROYAL', '0603WAF5602T5E', ''),
    ('150K', '0603'): ('C22807', 'UNI-ROYAL', '0603WAF1503T5E', ''),
    ('470K', '0603'): ('C23178', 'UNI-ROYAL', '0603WAF4703T5E', ''),
    ('200K', '0603'): ('C25811', 'UNI-ROYAL', '0603WAF2003T5E', ''),
    ('500K', '0603'): ('C2902631', 'Viking Tech', 'AR03BTCX5003N', '0.1 % thin film: keeps the stock firmware 12 V scaling (v3.3 uses 500K)'),
    ('523K', '0603'): ('C203665', 'Bourns', 'CR0603-FX-5233ELF', ''),
    ('1M', '0603'): ('C22935', 'UNI-ROYAL', '0603WAF1004T5E', ''),
    ('120R', '0805'): ('C17437', 'UNI-ROYAL', '0805W8F1200T5E', ''),
    ('10K B3950', '0603'): ('C279936', 'Sunlord', 'SDNT1608X103F3950FTF', 'NTC 10k 1 % B3950'),
    # ---------------- capacitors
    ('10pF', '0603'): ('C1634', 'Samsung', 'CL10C100JB8NNNC', ''),
    ('22pF', '0603'): ('C1653', 'Samsung', 'CL10C220JB8NNNC', ''),
    ('33pF', '0603'): ('C1663', 'Samsung', 'CL10C330JB8NNNC', ''),
    ('39pF', '0603'): ('C1666', 'Fenghua', '0603CG390J500NT', ''),
    ('3.3nF', '0603'): ('C1613', 'Samsung', 'CL10B332KB8NNNC', ''),
    ('6.8nF', '0603'): ('C1631', 'Fenghua', '0603B682K500NT', ''),
    ('100nF', '0603'): ('C14663', 'YAGEO', 'CC0603KRX7R9BB104', '50 V X7R'),
    ('100nF/100V', '0603'): ('C88219', 'Fenghua', '0603B104K101NT', '100 V X7R'),
    ('1uF', '0603'): ('C15849', 'Samsung', 'CL10A105KB8NNNC', ''),
    ('10uF', '0805'): ('C15850', 'Samsung', 'CL21A106KAYNNNE', '25 V X5R'),
    ('22uF', '0805'): ('C45783', 'Samsung', 'CL21A226MAQNNNE', '25 V X5R'),
    ('2.2uF/100V', '1210'): ('C86054', 'Murata', 'GRM32ER72A225KA35L', '100 V X7R'),
    ('47uF/10V', '1210'): ('C77101', 'Murata', 'GRM32ER61C476KE15L', '16 V X5R'),
    ('150uF/10V', 'CP_EIA-7343-31_Kemet-D'): ('C49332977', '', 'TA10R0M150AR40', '7343 tantalum 10 V 40 mOhm (lower-profile 7343-19 body fits the D-case land); alt KEMET T495D157K010ATE100 (C122324)'),
    # ---------------- inductors
    ('47nH', '0603'): ('C29683', 'Sunlord', 'SDCL1608C47NJTDF', ''),
    ('8.2uH Isat>=5.5A', 'L_Bourns_SRP7028A_7.3x6.6mm'): ('C2041815', 'Bourns', 'SRP7028A-8R2M', 'low LCSC stock; alt SXN SMMS0630-8R2M (C128691, 7.3x6.6, Isat 6 A)'),
    ('1.0uH Isat>=4A', 'L_Coilcraft_XAL4020-XXX'): ('C98359', 'Sunlord', 'WPN4020H1R0MT', '4x4 mm, Isat 5.8 A, 26 mOhm; Coilcraft XAL4020-102ME is the reference part (not on LCSC)'),
    ('2.2uH 3A', 'L_Coilcraft_XAL4020-XXX'): ('C3151182', 'Coilcraft', 'XAL4020-222MEC', ''),
    # ---------------- diodes / protection / LEDs
    ('PTC 1.1A/48V', '1812'): ('C19723490', 'LUTE', '1812L110/48QR', '1.1 A hold, 48 V max: no 1812 1.1 A/60 V part is stocked (see design review)'),
    ('SMBJ33CA', 'D_SMB'): ('C78420', 'Brightking', 'SMBJ33CA', ''),
    ('SS310 (100V 3A)', 'D_SMA'): ('C7420364', 'hongjiacheng', 'SS310', ''),
    ('SS56 (60V 5A)', 'D_SMC'): ('C24138', 'MDD', 'SS56C', ''),
    ('SS34', 'D_SMA'): ('C8678', 'MDD', 'SS34', ''),
    ('SS54', 'D_SMA'): ('C22452', 'MDD', 'SS54', ''),
    ('B5819W', 'D_SOD-123'): ('C8598', 'Changjiang', 'B5819W SL', ''),
    ('ESD56151W05 (5V)', 'D_SOD-323'): ('C915918', 'WILLSEMI', 'ESD56151W05-2/TR', ''),
    ('NUP2105L', 'SOT-23'): ('C14486', 'onsemi', 'NUP2105LT1G', ''),
    ('SP0504BAHTG', 'SOT-23-5'): ('C10675', 'Littelfuse', 'SP0504BAHTG', ''),
    ('USBLC6-2SC6', 'SOT-23-6'): ('C7519', 'STMicroelectronics', 'USBLC6-2SC6', ''),
    ('RED CHG', '0603'): ('C2286', 'KENTO', 'KT-0603R', ''),
    ('GREEN FULL', '0603'): ('C2986030', 'Everlight', '19-217/G7C-AN1P2/6T', 'yellow-green, Vf ~2 V'),
    ('GREEN PWR', '0603'): ('C2986030', 'Everlight', '19-217/G7C-AN1P2/6T', 'yellow-green, Vf ~2 V (driven from 3.3 V via 4.7k)'),
    ('AMBER R/O', '0603'): ('C965800', 'XINGLIGHT', 'XL-1608UOC-06', 'orange 605 nm'),
    ('BLUE NET', '0603'): ('C965807', 'XINGLIGHT', 'XL-1608UBC-04', ''),
    # ---------------- transistors
    ('AO3401A', 'SOT-23'): ('C15127', 'AOS', 'AO3401A', ''),
    ('2N7002', 'SOT-23'): ('C8545', 'Changjiang', '2N7002', ''),
    ('S8050', 'SOT-23'): ('C2146', 'Changjiang', 'S8050 J3Y', ''),
    # ---------------- ICs / modules
    ('TPS54360DDA', 'TI_SO-PowerPAD-8_ThermalVias'): ('C44377', 'Texas Instruments', 'TPS54360DDAR', ''),
    ('TP4056', 'SOIC-8-1EP_3.9x4.9mm_P1.27mm_EP2.41x3.3mm'): ('C16581', 'TOPPOWER', 'TP4056-42-ESOP8', ''),
    ('TPS62130RGT', 'VQFN-16-1EP_3x3mm_P0.5mm_EP1.68x1.68mm_ThermalVias'): ('C43590', 'Texas Instruments', 'TPS62130RGTR', ''),
    ('TLV62569DBV', 'SOT-23-5'): ('C141836', 'Texas Instruments', 'TLV62569DBVR', ''),
    ('REF3025 2.5V', 'SOT-23'): ('C11334', 'Texas Instruments', 'REF3025AIDBZR', ''),
    ('TLV7031DBV', 'SOT-23-5'): ('C2869832', 'Texas Instruments', 'TLV7031DBVR', ''),
    ('ESP32-WROVER-E-N16R8', 'ESP32-WROVER-E'): ('C529589', 'Espressif', 'ESP32-WROVER-E-N16R8', 'must be N16R8 (16 MB flash / 8 MB PSRAM) for stock OVMS firmware'),
    ('MAX7317AEE', 'QSOP-16_3.9x4.9mm_P0.635mm'): ('', 'Analog Devices (Maxim)', 'MAX7317AEE+T', 'not stocked by LCSC: PCBWay to source (DigiKey/Mouser). Required by stock firmware.'),
    ('74AHC1G125', 'SOT-23-5'): ('C7468', 'Texas Instruments', 'SN74AHC1G125DBVR', ''),
    ('74LVC1G32', 'SOT-23-5'): ('C10096', 'Texas Instruments', 'SN74LVC1G32DBVR', ''),
    ('SN65HVD233D', 'SOIC-8_3.9x4.9mm_P1.27mm'): ('C61643', 'Texas Instruments', 'SN65HVD233DR', ''),
    ('MCP2515-I/SO', 'SOIC-18W_7.5x11.6mm_P1.27mm'): ('C12368', 'Microchip', 'MCP2515-I/SO', ''),
    ('16MHz', 'Crystal_SMD_3225-4Pin_3.2x2.5mm'): ('C12668', 'YXC', 'X322516MOB4SI', '12 pF load'),
    ('TXS0104EPW', 'TSSOP-14_4.4x5mm_P0.65mm'): ('C44955', 'Texas Instruments', 'TXS0104EPWR', ''),
    ('CP2102N-A02-GQFN24', 'QFN-24-1EP_4x4mm_P0.5mm_EP2.6x2.6mm'): ('C969151', 'Skyworks/Silicon Labs', 'CP2102N-A02-GQFN24R', ''),
    ('SIM7600G-H', 'SIM7600G-H'): ('', 'SIMCom', 'SIM7600G-H (LCC)', 'not stocked by LCSC as the LCC module: PCBWay to source or consign. Must be the LCC solder module, NOT the -PCIE card.'),
    # ---------------- electromechanical
    ('RESET', 'SW_Push_1P1T_NO_CK_KMR2'): ('C221682', 'C&K', 'KMR241GLFS', 'KMR2 family, same body/land as KMR221GLFS (4 N force); swapped for JLC stock'),
    ('BOOT', 'SW_Push_1P1T_NO_CK_KMR2'): ('C221682', 'C&K', 'KMR241GLFS', 'KMR2 family, same body/land as KMR221GLFS (4 N force); swapped for JLC stock'),
    ('MODEM PWR', 'SW_Push_1P1T_NO_CK_KMR2'): ('C221682', 'C&K', 'KMR241GLFS', 'KMR2 family, same body/land as KMR221GLFS (4 N force); swapped for JLC stock'),
    ('EG1215AA R/O-R/W', 'SW_SPDT_PCM12'): ('C221841', 'C&K', 'PCM12SMTR', 'LCSC stock is the C&K PCM12SMTR; E-Switch EG1215AA is the drop-in alternate (same land, same direction)'),
    ('10K 11-turn CUT-OFF ADJ', 'Potentiometer_Bourns_3224W_Vertical'): ('C81348', 'Bourns', '3224W-1-103E', ''),
    ('U.FL MAIN', 'U.FL_Hirose_U.FL-R-SMT-1_Vertical'): ('C88374', 'Hirose', 'U.FL-R-SMT-1(80)', ''),
    ('U.FL AUX', 'U.FL_Hirose_U.FL-R-SMT-1_Vertical'): ('C88374', 'Hirose', 'U.FL-R-SMT-1(80)', ''),
    ('U.FL GNSS', 'U.FL_Hirose_U.FL-R-SMT-1_Vertical'): ('C88374', 'Hirose', 'U.FL-R-SMT-1(80)', ''),
    ('NANO SIM', 'nanoSIM_GCT_SIM8060-6-0-14-00'): ('C2943124', 'GCT', 'SIM8060-6-1-14-00-A', 'Same body and PCB layout as -6-0-14-00 (GCT drawing: digit 3 = card-detect switch 0/1, -A = tape & reel). Its switch closes C5 to the shell; both are GND here, so it is harmless. Do NOT accept other nano-SIM holders (different land).'),
    ('microSD', 'microSD_HC_Hirose_DM3AT-SF-PEJM5'): ('C114218', 'Hirose', 'DM3AT-SF-PEJM5', ''),
    ('USB-C', 'USB_C_Receptacle_HRO_TYPE-C-31-M-12'): ('C165948', 'Korean Hroparts', 'TYPE-C-31-M-12', ''),
    ('BATTERY 1S (JST-PH)', 'JST_PH_S2B-PH-SM4-TB_1x02-1MP_P2.00mm_Horizontal'): ('C295747', 'JST', 'S2B-PH-SM4-TB(LF)(SN)', 'pin 1 = +'),
    ('FAN 3.3V (JST XH)', 'JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical'): ('C158012', 'JST', 'B2B-XH-A(LF)(SN)', 'THT'),
    ('*', 'PinHeader_1x02_P2.54mm_Vertical'): ('C492401', 'XFCN', 'PZ254V-11-02P', '2.54 mm 1x2 jumper header, THT; jumpers are OPEN by default (shunts supplied loose, see extra line)'),
    ('OBD2 MALE (J1962)', 'OBD2_Male_J1962_RA_Jiatel_CR-PG001'): ('', 'Jiatel', 'CR-PG001', 'THT, not on LCSC: PCBWay to source from Jiatel or consign. Meter-check pin 16 = outer row, +x end.'),
}

# BOM-only lines (no footprint / no placement): loose items PCBWay packs with the boards
EXTRA = [
    dict(qty=10, refs='(loose, for JP1-JP10)', value='Jumper shunt 2.54 mm 1x2, long handle', package='P=2.54mm', type='Loose',
         mfr='XKB Connection', mpn='X2541-A1NIB', lcsc='C2938578', note='Do NOT fit - supply loose in the bag with the boards. All jumpers ship open.'),
]

PKGS = ('0402', '0603', '0805', '1206', '1210', '1812')


def pkg_of(fp):
    name = fp.split(':')[1] if ':' in fp else fp
    for k in PKGS:
        if '_%s_' % k in name:
            return k
    return name


def apply(components):
    missing = []
    for c in components:
        f = c['fields']
        if c['lib'].startswith('power:') or not c['fp'] or f.get('DNP') == 'yes':
            continue
        key = (c['value'], pkg_of(c['fp']))
        if key not in S:
            key = ('*', pkg_of(c['fp']))
        if key not in S:
            missing.append((c['ref'],) + key)
            continue
        lcsc, mfr, mpn, note = S[key]
        f.pop('LCSC', None); f.pop('MPN', None); f.pop('MFR', None); f.pop('Note', None)
        if lcsc: f['LCSC'] = lcsc
        if mfr: f['MFR'] = mfr
        f['MPN'] = mpn
        if note: f['Note'] = note
    return missing
