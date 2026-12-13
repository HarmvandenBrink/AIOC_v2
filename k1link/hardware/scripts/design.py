"""Innoshift K1 Link (standalone) - single source of truth: parts, nets and placement.
ESP32-S3 module + ES8311 audio codec + 12 V input with switched, soft-started radio supply + K1 radio interface.
Net names as on the schematic labels; on the PCB every net except GND gets a leading '/'."""
BOARD = (100.0, 100.0, 174.0, 153.0)                     # x0, y0, x1, y1 [mm]
U1_AT = (110.5, 140.2)                                   # ESP32-S3-WROOM-1, antenna at the bottom board edge
ANT_KEEPOUT = (100.0, 146.95, 134.5, 153.0)              # no copper, no parts (module antenna)
HOLES = [(103.5, 103.5), (141.5, 149.5), (170.5, 103.5), (170.5, 149.5)]

R0603 = ("Resistor_SMD", "R_0603_1608Metric"); C0603 = ("Capacitor_SMD", "C_0603_1608Metric"); C0805 = ("Capacitor_SMD", "C_0805_2012Metric")
C1206 = ("Capacitor_SMD", "C_1206_3216Metric"); L0603 = ("Inductor_SMD", "L_0603_1608Metric"); L1206 = ("Inductor_SMD", "L_1206_3216Metric")
LED0603 = ("LED_SMD", "LED_0603_1608Metric"); SOD123 = ("Diode_SMD", "D_SOD-123")
BEAD = "600R@100MHz"; BEAD_HC = "600R@100MHz/2A"
RSYM = "Device:R"; CSYM = "Device:C"; LSYM = "Device:L"; FBSYM = "Device:FerriteBead"

P = []
def part(ref, value, fp, x, y, rot, nets, lcsc="", sym=None, note=""):
    if sym is None: sym = RSYM if ref[0] == "R" else CSYM if ref[0] == "C" else FBSYM if ref.startswith("FB") else LSYM if ref[0] == "L" else None
    P.append(dict(ref=ref, value=value, fp=fp, x=x, y=y, rot=rot, nets=nets, lcsc=lcsc, sym=sym, note=note))

# ---------------------------------------------------------------- 12 V input: filter, reverse-polarity diode, TVS
part("J3", "12V IN / GND / GND / 12V RADIO", ("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_PT-1,5-4-3.5-H_1x04_P3.50mm_Horizontal"), 135.0, 105.0, 180,
     {"1": "12V_IN", "2": "GND", "3": "GND", "4": "12V_OUT"}, "", "Connector:Screw_Terminal_01x04", "THT, hand-soldered")
part("FB11", BEAD_HC, L1206, 141.2, 103.6, 0, {"1": "12V_IN", "2": "12V_A"}, "C840591")
part("C46", "1n", C0603, 139.6, 106.6, 0, {"1": "12V_IN", "2": "GND"}, "C1588")
part("D5", "SS34", ("Diode_SMD", "D_SMA"), 147.9, 103.6, 180, {"1": "12V_P", "2": "12V_A"}, "C8678", "Device:D_Schottky")
part("D6", "SMBJ15A", ("Diode_SMD", "D_SMB"), 155.0, 108.2, 270, {"1": "12V_P", "2": "GND"}, "C78409", "Device:D_TVS")
part("C40", "100n", C0603, 150.6, 106.9, 270, {"1": "12V_P", "2": "GND"}, "C14663")
part("C41", "10u/50V", C1206, 152.4, 109.0, 270, {"1": "12V_P", "2": "GND"}, "C13585")
# ---------------------------------------------------------------- radio supply switch with soft start
part("Q2", "AO4407A", ("Package_SO", "SOIC-8_3.9x4.9mm_P1.27mm"), 148.0, 112.4, 270,
     {"1": "12V_P", "2": "12V_P", "3": "12V_P", "4": "PWR_GATE", "5": "12V_SW", "6": "12V_SW", "7": "12V_SW", "8": "12V_SW"}, "C16072", "Transistor_FET:IRF7404")
part("R24", "10K", R0603, 146.09, 107.5, 270, {"1": "12V_P", "2": "PWR_GATE"}, "C25804")
part("C43", "10u/50V", C1206, 143.9, 107.5, 270, {"1": "12V_P", "2": "PWR_GATE"}, "C13585")
part("R25", "10K", R0603, 141.4, 109.0, 0, {"1": "PWR_EN_N", "2": "PWR_GATE"}, "C25804")
part("C42", "100n", C0603, 144.3, 112.4, 270, {"1": "PWR_GATE", "2": "12V_SW"}, "C14663")
part("C44", "100n", C0603, 152.0, 114.9, 0, {"1": "12V_SW", "2": "GND"}, "C14663")
part("FB10", BEAD_HC, L1206, 129.4, 111.4, 180, {"1": "12V_SW", "2": "12V_OUT"}, "C840591")
part("C45", "1n", C0603, 125.9, 111.4, 180, {"1": "12V_OUT", "2": "GND"}, "C1588")
part("Q1", "BC847BS", ("Package_TO_SOT_SMD", "SOT-363_SC-70-6"), 150.0, 121.5, 0,
     {"1": "GND", "2": "Q1A_B", "3": "Q1B_C", "4": "GND", "5": "Q1B_B", "6": "Q1A_C"}, "C8653", "Transistor_BJT:BC847BS")
part("R10", "1.5K", R0603, 147.4, 121.5, 0, {"1": "PWR_EN", "2": "Q1A_B"}, "C22843")
part("R26", "100K", R0603, 147.4, 123.1, 0, {"1": "GND", "2": "Q1A_B"}, "C25803")
part("R12", "22R", R0603, 153.0, 120.3, 0, {"1": "Q1A_C", "2": "PWR_EN_N"}, "C23345")
part("R11", "1.5K", R0603, 153.0, 121.9, 180, {"1": "PTT", "2": "Q1B_B"}, "C22843")
part("R27", "100K", R0603, 153.0, 123.5, 180, {"1": "GND", "2": "Q1B_B"}, "C25803")
part("R13", "22R", R0603, 158.6, 129.0, 270, {"1": "Q1B_C", "2": "RADIO-PTT1"}, "C23345")
# ---------------------------------------------------------------- 3.3 V supply: filter, diode-OR with USB, buck converter
part("FB3", BEAD, L0603, 153.6, 103.6, 0, {"1": "12V_P", "2": "12V_L"}, "C1002")
part("C24", "10u/50V", C1206, 157.4, 104.5, 270, {"1": "12V_L", "2": "GND"}, "C13585")
part("C47", "100n", C0603, 159.2, 104.5, 270, {"1": "12V_L", "2": "GND"}, "C14663")
part("R34", "100K", R0603, 160.6, 104.6, 270, {"1": "12V_L", "2": "VSENSE"}, "C25803")
part("R35", "10K", R0603, 160.6, 107.3, 270, {"1": "VSENSE", "2": "GND"}, "C25804")
part("C63", "100n", C0603, 159.2, 107.3, 270, {"1": "VSENSE", "2": "GND"}, "C14663")
part("D7", "B5819W", SOD123, 164.5, 103.4, 180, {"1": "VIN_BUCK", "2": "12V_L"}, "C8598", "Device:D_Schottky")
part("D8", "B5819W", SOD123, 172.3, 110.2, 270, {"1": "VIN_BUCK", "2": "VBUS_USB"}, "C8598", "Device:D_Schottky")
part("C50", "10u/50V", C1206, 169.0, 107.2, 180, {"1": "VIN_BUCK", "2": "GND"}, "C13585")
part("C51", "100n", C0603, 169.0, 108.95, 180, {"1": "VIN_BUCK", "2": "GND"}, "C14663")
part("U4", "AP63203WU-7", ("Package_TO_SOT_SMD", "TSOT-23-6"), 169.0, 111.5, 180,
     {"1": "+3V3", "2": "VIN_BUCK", "3": "VIN_BUCK", "4": "GND", "5": "BUCK_SW", "6": "BUCK_BST"}, "C780769", "Regulator_Switching:AP63203WU")
part("C52", "100n", C0603, 167.7, 114.1, 270, {"1": "BUCK_BST", "2": "BUCK_SW"}, "C14663")
part("L1", "4.7uH/3.3A", ("Inductor_SMD", "L_Changjiang_FNR5040S"), 164.3, 111.5, 0, {"1": "+3V3", "2": "BUCK_SW"}, "C167963")
part("C53", "22u/25V", C0805, 159.9, 110.4, 0, {"1": "GND", "2": "+3V3"}, "C45783")
part("C54", "22u/25V", C0805, 159.9, 112.6, 0, {"1": "GND", "2": "+3V3"}, "C45783")
# ---------------------------------------------------------------- ESP32-S3 module
part("U1", "ESP32-S3-WROOM-1-N16R8", ("RF_Module", "ESP32-S3-WROOM-1"), U1_AT[0], U1_AT[1], 180,
     {"1": "GND", "2": "+3V3", "3": "EN", "4": "I2S_DOUT", "5": "I2S_LRCK", "6": "I2S_DIN", "7": "I2S_BCLK", "8": "I2S_MCLK", "9": "I2C_SCL", "10": "I2C_SDA",
      "11": "RADIO_URX", "12": "RADIO_UTX", "13": "USB_DN", "14": "USB_DP", "17": "PTT", "18": "VSENSE", "19": "AUX_IN", "20": "PWR_EN", "21": "LED_STATUS", "22": "LED_TX",
      "27": "BOOT", "40": "GND", "41": "GND"}, "C2913202", "RF_Module:ESP32-S3-WROOM-1")
part("C56", "100n", C0603, 121.7, 144.825, 90, {"1": "GND", "2": "+3V3"}, "C14663")
part("C55", "22u/25V", C0805, 123.8, 144.825, 90, {"1": "GND", "2": "+3V3"}, "C45783")
part("R32", "10K", R0603, 125.6, 143.7, 90, {"1": "+3V3", "2": "EN"}, "C25804")
part("C62", "1u/50V", C0603, 127.2, 143.7, 90, {"1": "GND", "2": "EN"}, "C15849")
part("SW2", "B3U-1000P (BOOT)", ("Button_Switch_SMD", "SW_SPST_B3U-1000P"), 102.0, 123.8, 90, {"1": "BOOT", "2": "GND"}, "C231329", "Switch:SW_Push")
part("D1", "GREEN", LED0603, 105.6, 122.8, 0, {"1": "GND", "2": "LED_STATUS_A"}, "C72043", "Device:LED")
part("D2", "RED", LED0603, 105.6, 124.525, 0, {"1": "GND", "2": "LED_TX_A"}, "C2286", "Device:LED")
part("R14", "1.5K", R0603, 109.865, 125.3, 90, {"1": "LED_STATUS", "2": "LED_STATUS_A"}, "C22843")
part("R15", "1.5K", R0603, 108.595, 125.3, 90, {"1": "LED_TX", "2": "LED_TX_A"}, "C22843")
part("D9", "GREEN", LED0603, 146.0, 150.4, 0, {"1": "GND", "2": "LED_PWR_A"}, "C72043", "Device:LED")
part("R16", "5.1K", R0603, 148.8, 150.4, 0, {"1": "LED_PWR_A", "2": "+3V3"}, "C23186")
# ---------------------------------------------------------------- USB-C (flashing, console, bench supply)
part("J1", "USB4105-GF-A", ("Connector_USB", "USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal"), 102.3, 114.0, 270,
     {"A4": "VBUS_USB", "A9": "VBUS_USB", "B4": "VBUS_USB", "B9": "VBUS_USB", "A1": "GND", "A12": "GND", "B1": "GND", "B12": "GND", "S1": "GND",
      "A5": "CC1", "B5": "CC2", "A6": "USB_DP", "B6": "USB_DP", "A7": "USB_DN", "B7": "USB_DN"}, "C2988369", "Connector:USB_C_Receptacle_USB2.0")
part("R7", "5.1K", R0603, 108.5, 107.0, 180, {"1": "GND", "2": "CC1"}, "C23186")
part("R6", "5.1K", R0603, 108.5, 121.0, 180, {"1": "GND", "2": "CC2"}, "C23186")
part("U6", "USBLC6-2SC6", ("Package_TO_SOT_SMD", "SOT-23-6"), 111.0, 114.0, 0,
     {"1": "USB_DN", "2": "GND", "3": "USB_DP", "4": "USB_DP", "5": "VBUS_USB", "6": "USB_DN"}, "C7519", "Power_Protection:USBLC6-2SC6")
part("R30", "10K", R0603, 115.3, 114.0, 0, {"1": "VBUS_USB", "2": "GND"}, "C25804")
# ---------------------------------------------------------------- audio codec
CX, CY = 132.0, 139.4
part("U5", "ES8311", ("Package_DFN_QFN", "QFN-20-1EP_3x3mm_P0.4mm_EP1.65x1.65mm"), CX, CY, 270,
     {"1": "I2C_SCL", "2": "MCLK_R", "3": "+3V3", "4": "+3V3", "5": "GND", "6": "BCLK_R", "7": "I2S_DIN", "8": "I2S_LRCK", "9": "I2S_DOUT", "10": "GND",
      "11": "+3V3A", "12": "CODEC_OUT", "14": "DACVREF", "15": "ADCVREF", "16": "VMID", "17": "MIC_N", "18": "MIC_P", "19": "I2C_SDA", "20": "GND", "21": "GND"},
     "C962342", "k1link:ES8311")
part("R38", "22R", R0603, 124.0, 136.57, 0, {"1": "I2S_MCLK", "2": "MCLK_R"}, "C23345")
part("R39", "22R", R0603, 124.0, 138.2, 0, {"1": "I2S_BCLK", "2": "BCLK_R"}, "C23345")
part("C59", "100n", C0603, CX - 2.0, CY - 3.6, 0, {"1": "GND", "2": "+3V3"}, "C14663")
part("R36", "5.1K", R0603, 136.6, 133.4, 270, {"1": "+3V3", "2": "I2C_SDA"}, "C23186")
part("R37", "5.1K", R0603, 135.0, 133.4, 270, {"1": "+3V3", "2": "I2C_SCL"}, "C23186")
part("C58", "100n", C0603, 128.9, 142.6, 0, {"1": "GND", "2": "+3V3A"}, "C14663")
part("C57", "10u/10V", C0603, 128.9, 144.3, 0, {"1": "GND", "2": "+3V3A"}, "C19702")
part("FB12", BEAD, L0603, 128.9, 146.0, 0, {"1": "+3V3", "2": "+3V3A"}, "C1002")
part("C64", "1u/50V", C0603, 131.0, 143.2, 90, {"1": "TXA", "2": "CODEC_OUT"}, "C15849")
part("C65", "1u/50V", C0603, 132.4, 143.2, 90, {"1": "GND", "2": "DACVREF"}, "C15849")
part("C66", "1u/50V", C0603, 133.8, 143.2, 90, {"1": "GND", "2": "ADCVREF"}, "C15849")
part("C67", "1u/50V", C0603, 135.2, 143.2, 90, {"1": "GND", "2": "VMID"}, "C15849")
part("C69", "1u/50V", C0603, 136.2, 139.4, 0, {"1": "MIC_P", "2": "AF_RX"}, "C15849")
part("C68", "1u/50V", C0603, 136.2, 141.0, 0, {"1": "MIC_N", "2": "GND"}, "C15849")
# ---------------------------------------------------------------- audio level matching
part("R41", "1.5K", R0603, 139.2, 139.4, 0, {"1": "AF_RX", "2": "GND"}, "C22843")
part("C70", "1n", C0603, 139.2, 137.8, 0, {"1": "AF_RX", "2": "GND"}, "C1588")
part("R40", "10K", R0603, 139.2, 141.0, 0, {"1": "AF_RX", "2": "RADIO-SPK"}, "C25804")
part("R42", "10K", R0603, 133.0, 145.6, 0, {"1": "TXA", "2": "AF_TX"}, "C25804")
part("R43", "1.5K", R0603, 136.0, 145.6, 0, {"1": "AF_TX", "2": "GND"}, "C22843")
part("C13", "4.7u/10V", C0603, 136.0, 147.3, 0, {"1": "AF_TX", "2": "RADIO-MIC"}, "C19666")
# ---------------------------------------------------------------- radio serial port, AUX input
part("R18", "10K", R0603, 156.6, 127.2, 0, {"1": "AUX_IN", "2": "RADIO-COS"}, "C25804")
part("R8", "100R", R0603, 156.6, 130.6, 0, {"1": "RADIO_UTX", "2": "RADIO-PTT1"}, "C22775")
part("R9", "4.7K", R0603, 156.6, 134.0, 0, {"1": "RADIO_URX", "2": "RADIO-TX"}, "C23162")
# ---------------------------------------------------------------- K1 cable connector with a C-L-C filter in every line
K1_X = dict(cb=160.0, fb=162.4, ca=165.0, hdr=168.3)
K1 = [("COS", "RADIO-COS", "1n", 127.2), ("PTT", "RADIO-PTT1", "100p", 130.6), ("TX", "RADIO-TX", "100p", 134.0), ("SPK", "RADIO-SPK", "1n", 137.4), ("MIC", "RADIO-MIC", "1n", 140.8)]
CAPL = {"1n": "C1588", "100p": "C14858"}
for i, (n, inner, cb, y) in enumerate(K1):
    part("C%d" % (30 + i), "100p", C0603, K1_X["ca"], y + 0.775, 270, {"1": "K_" + n, "2": "GND"}, "C14858")
    part("FB%d" % (4 + i), BEAD, L0603, K1_X["fb"], y, 0, {"1": inner, "2": "K_" + n}, "C1002")
    part("C%d" % (35 + i), cb, C0603, K1_X["cb"], y + 0.775, 270, {"1": inner, "2": "GND"}, CAPL[cb])
part("J4", "K1 cable", ("Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical"), K1_X["hdr"], 126.38, 0,
     {"1": "GND", "2": "K_COS", "3": "K_PTT", "4": "K_TX", "5": "K_SPK", "6": "K_MIC"}, "", "Connector:Conn_01x06_Pin", "THT, hand-soldered")
for i, (x, y) in enumerate(HOLES): part("H%d" % (i + 1), "M3", ("MountingHole", "MountingHole_3.2mm_M3"), x, y, 0, {}, "", "Mechanical:MountingHole", "no part")

# placement refinements after the collision check (applied on top of the positions above)
MOVE = {"C62": (126.9, 143.7), "R32": (125.3, 143.7), "C64": (131.3, 143.5), "C65": (132.8, 143.5), "C66": (134.3, 143.5), "C67": (135.8, 143.5),
        "R10": (146.8, 121.5), "R26": (146.8, 123.1), "R11": (153.3, 121.9), "R12": (153.3, 120.3), "R27": (153.3, 123.5),
        "D6": (155.5, 108.2), "C24": (158.5, 104.5), "C47": (160.2, 104.5), "R34": (161.6, 104.6), "R35": (161.6, 107.3), "C63": (160.2, 107.3), "D9": (160.7, 119.3), "R16": (163.5, 119.3),
        "C50": (169.0, 108.2), "C51": (169.0, 109.95), "U4": (169.0, 112.5), "C52": (167.7, 115.1), "L1": (164.3, 112.5), "C53": (159.9, 111.4), "C54": (159.9, 113.6),
        "D8": (172.3, 111.2), "C45": (125.6, 111.4)}
for _p in P:
    if _p["ref"] in MOVE: _p["x"], _p["y"] = MOVE[_p["ref"]]
def pcbnet(n): return n if n == "GND" else "/" + n
UNVERIFIED_LCSC = {"C1588", "C25804", "C25803"}       # from memory of JLCPCB's basic-parts list, not looked up in this project
