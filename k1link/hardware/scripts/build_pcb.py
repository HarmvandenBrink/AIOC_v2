#!/usr/bin/python3
"""Innoshift K1 Link: generate the unrouted board from design.py.   usage: build_pcb.py <output.kicad_pcb>"""
import sys, os, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
dst = sys.argv[1]
MM = pcbnew.FromMM; mm = pcbnew.ToMM
def P(x, y): return pcbnew.VECTOR2I(MM(x), MM(y))
FPL = "/usr/share/kicad/footprints/"
b = pcbnew.BOARD()
def net(name):
    name = D.pcbnet(name); n = b.FindNet(name)
    if n is None: n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n
fps = {}
for q in D.P:
    f = pcbnew.FootprintLoad(FPL + q["fp"][0] + ".pretty", q["fp"][1])
    f.SetReference(q["ref"]); f.SetValue(q["value"]); f.SetPosition(P(q["x"], q["y"])); f.SetOrientationDegrees(q["rot"])
    f.SetFPID(pcbnew.LIB_ID(q["fp"][0], q["fp"][1]))
    seen = set()
    for p in f.Pads():
        if p.GetNumber() in q["nets"]: p.SetNet(net(q["nets"][p.GetNumber()])); seen.add(p.GetNumber())
    assert seen == set(q["nets"]), (q["ref"], sorted(set(q["nets"]) - seen))
    if q["ref"] == "U1":                                  # the library footprint has 0.2 mm thermal vias in its ground pad; 0.3 mm is the 2-layer minimum at JLCPCB
        for p in f.Pads():
            if p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH and mm(p.GetDrillSize().x) < 0.3: p.SetDrillSize(pcbnew.VECTOR2I(MM(0.3), MM(0.3)))
    f.Value().SetVisible(False)
    r = q["ref"]
    if r[0] in "RCHLD" or r.startswith("FB") or r.startswith("SW") or r in ("J3", "U4"): f.Reference().SetVisible(False)
    b.Add(f); fps[r] = f
X0, Y0, X1, Y1 = D.BOARD
for (ax, ay, bx, by) in ((X0, Y0, X1, Y0), (X1, Y0, X1, Y1), (X1, Y1, X0, Y1), (X0, Y1, X0, Y0)):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetStart(P(ax, ay)); s.SetEnd(P(bx, by)); s.SetLayer(pcbnew.Edge_Cuts); s.SetWidth(MM(0.1)); b.Add(s)
def zone(netname, layer, pts, prio=0, thermal=True):
    z = pcbnew.ZONE(b); z.SetLayer(layer); o = z.Outline(); o.NewOutline()
    for x, y in pts: o.Append(MM(x), MM(y))
    z.SetNet(net(netname)); z.SetLocalClearance(MM(0.25)); z.SetMinThickness(MM(0.2)); z.SetAssignedPriority(prio)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL if thermal else pcbnew.ZONE_CONNECTION_FULL)
    z.SetThermalReliefGap(MM(0.3)); z.SetThermalReliefSpokeWidth(MM(0.8)); z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    b.Add(z)
for layer in (pcbnew.F_Cu, pcbnew.B_Cu): zone("GND", layer, [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)])
T = pcbnew.F_Cu
# copper areas of the 12 V path (top layer): low resistance and heat spreading for the diode, TVS and switch
zone("12V_IN", T, [(133.3, 101.2), (140.45, 101.2), (140.45, 105.35), (139.45, 105.35), (139.45, 107.35), (133.3, 107.35)], 1)
zone("12V_A", T, [(142.0, 101.2), (147.3, 101.2), (147.3, 105.2), (142.0, 105.2)], 1)
zone("12V_P", T, [(147.75, 101.2), (153.45, 101.2), (153.45, 104.65), (156.9, 104.65), (156.9, 107.6), (153.6, 107.6), (153.6, 108.35), (150.65, 108.35),
                  (150.65, 110.95), (146.85, 110.95), (146.85, 107.45), (142.8, 107.45), (142.8, 105.5), (147.75, 105.5)], 1)
zone("12V_SW", T, [(143.6, 112.6), (145.0, 112.6), (145.0, 113.85), (151.85, 113.85), (151.85, 116.0), (143.6, 116.0)], 1)
zone("12V_OUT", T, [(122.7, 102.9), (126.2, 102.9), (126.2, 109.9), (128.65, 109.9), (128.65, 112.6), (126.0, 112.6), (126.0, 107.6), (122.7, 107.6)], 1)
def silk(txt, x, y, size=1.0, rot=0, layer=pcbnew.F_SilkS, thick=None):
    t = pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(thick or size * 0.15)); t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    b.Add(t)
B = pcbnew.B_SilkS
silk("INNOSHIFT", 131.5, 120.3, 2.6, thick=0.42); silk("K1 LINK  rev 1", 131.5, 123.7, 1.2, thick=0.18)
for lab, y in zip(["GND", "AUX", "PTT", "TXD", "SPK", "MIC"], [126.38 + 2.54 * i for i in range(6)]): silk(lab, 171.9, y, 0.8)
for lab, x in zip(["+12V", "GND", "GND", "RADIO"], [135.0, 131.5, 128.0, 124.3]): silk(lab, x, 109.3, 0.8)
silk("USB", 111.5, 109.9, 1.0); silk("BOOT", 105.4, 126.3, 0.8); silk("PWR", 160.7, 120.9, 0.8)
silk("INNOSHIFT B.V.", 137.0, 107.6, 3.0, layer=B, thick=0.45)
silk("K1 Link rev 1 - stand-alone Wi-Fi remote for a K1 handheld radio", 137.0, 112.6, 0.9, layer=B)
silk("ESP32-S3 + ES8311.  Inspired by the AIOC by Simon Kueppers.  MIT License", 137.0, 114.6, 0.9, layer=B)
silk("J3: +12V IN | GND | GND | +12V RADIO (switched).  External fuse 3 A!", 137.0, 118.0, 0.9, layer=B)
silk("LEDs: D1 green = status, D2 red = transmit, D9 green = 3.3 V", 137.0, 121.0, 0.9, layer=B)
silk("J4: 1 GND  2 AUX  3 PTT  4 TXD  5 SPK  6 MIC", 150.0, 145.0, 0.9, layer=B)
silk("ANTENNA - keep clear", 117.0, 150.0, 1.0, layer=B)
tb = b.GetTitleBlock(); tb.SetTitle("Innoshift K1 Link"); tb.SetRevision("1"); tb.SetCompany("Innoshift B.V.")
b.GetDesignSettings().SetBoardThickness(MM(1.6))
pcbnew.SaveBoard(dst, b)
def pp(ref, num): return sorted((round(mm(p.GetPosition().x), 3), round(mm(p.GetPosition().y), 3)) for p in fps[ref].Pads() if p.GetNumber() == num)
chk = {("U1", "1"): (119.25, 145.46), ("U1", "14"): (119.25, 128.95), ("U1", "17"): (114.945, 127.7), ("U1", "27"): (101.75, 128.95), ("U5", "6"): (130.55, 138.6), ("U5", "1"): (132.8, 137.95),
       ("U5", "19"): (133.45, 139.0), ("U5", "11"): (131.2, 140.85), ("U4", "3"): (170.137, 111.55), ("U4", "5"): (167.863, 112.5), ("L1", "2"): (166.15, 112.5), ("D7", "1"): (166.15, 103.4),
       ("D8", "1"): (172.3, 109.55), ("C50", "1"): (170.475, 108.2), ("C52", "1"): (167.7, 114.325), ("SW2", "1"): (102.0, 125.5), ("U6", "1"): (109.863, 113.05), ("R14", "1"): (109.865, 126.125),
       ("C56", "2"): (121.7, 144.05), ("C64", "2"): (131.3, 142.725), ("J4", "6"): (168.3, 139.08), ("R13", "2"): (158.6, 129.825), ("Q1", "2"): (149.05, 121.5)}
bad = 0
for (ref, num), want in chk.items():
    got = pp(ref, num)[0]
    if abs(got[0] - want[0]) > 0.06 or abs(got[1] - want[1]) > 0.06: print("%-4s pad %-3s at %s, expected %s" % (ref, num, got, want)); bad += 1
print("orientation check: %d deviations" % bad)
print("J1:", {n: pp("J1", n) for n in ("A1", "A4", "A5", "B7", "A6", "A7", "B6", "B5", "A9", "A12")}, "S1:", pp("J1", "S1"))
print("U1 EP:", [(round(mm(p.GetPosition().x), 2), round(mm(p.GetPosition().y), 2), round(mm(p.GetSize().x), 2)) for p in fps["U1"].Pads() if p.GetNumber() == "41" and mm(p.GetSize().x) > 1])
