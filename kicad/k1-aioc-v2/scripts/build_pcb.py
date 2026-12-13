#!/usr/bin/python3
"""AIOC v2: add isolated USB section, 12V supply and radio power switch to the AIOC PCB."""
import pcbnew, sys
src, dst = sys.argv[1], sys.argv[2]
MM = pcbnew.FromMM; mm = pcbnew.ToMM
def P(x, y): return pcbnew.VECTOR2I(MM(x), MM(y))
b = pcbnew.LoadBoard(src)
DY = -40.0
FPL = "/usr/share/kicad/footprints/"

def net(name):
    n = b.FindNet(name)
    if n is None:
        n = pcbnew.NETINFO_ITEM(b, name); b.Add(n)
    return n

# --- 1. remove tracks that belonged to the old USB connector position ---------
for t in list(b.GetTracks()):
    n = t.GetNetname()
    kill = n in ("/VBUS", "/CC1", "/CC2", "/RADIO-PTT2")
    if n == "GND" and t.GetClass() != "PCB_VIA" and max(mm(t.GetStart().y), mm(t.GetEnd().y)) < 86.5 and t.GetLayerName() == "F.Cu": kill = True
    if n in ("/USB-DP", "/USB-DN"):
        ys = (mm(t.GetStart().y), mm(t.GetEnd().y))
        if max(ys) < 88.5 and t.GetLayerName() == "F.Cu": kill = True
        if t.GetClass() == "PCB_VIA" and ys[0] < 88.5: kill = True
    if kill: b.Delete(t)

# --- 2. move USB connector + tooling hole to the new top edge -------------------
for ref in ("J1", "H1"):
    f = b.FindFootprintByReference(ref); f.Move(P(0, DY))
for ref, x, y in (("R6", 105.2, 43.6), ("R7", 105.2, 47.2)):
    f = b.FindFootprintByReference(ref); f.SetPosition(P(x, y)); f.SetOrientationDegrees(90)

# --- 3. board outline ----------------------------------------------------------
for d in b.GetDrawings():
    if d.GetLayerName() != "Edge.Cuts": continue
    s, e = d.GetStart(), d.GetEnd()
    pts = sorted([(round(mm(s.x), 2), round(mm(s.y), 2)), (round(mm(e.x), 2), round(mm(e.y), 2))])
    if d.ShowShape() == "Arc":
        if max(pts[0][1], pts[1][1]) < 82: d.Move(P(0, DY))
    else:
        if pts == [(104.75, 80.0), (106.0, 80.0)] or pts == [(106.0, 80.0), (118.25, 80.0)]: d.Move(P(0, DY))
        elif pts == [(119.5, 81.25), (119.5, 89.0)]: d.SetStart(P(119.5, 89.0)); d.SetEnd(P(119.5, 81.25 + DY))
        elif pts == [(103.5, 81.25), (103.5, 110.25)]: d.SetStart(P(103.5, 110.25)); d.SetEnd(P(103.5, 81.25 + DY))

# --- 4. nets ---------------------------------------------------------------------
GNDU = net("/GNDU"); VBUSU = net("/VBUS_USB"); UCP = net("/UC_P"); UCN = net("/UC_N")
UDP = net("/UD_P"); UDN = net("/UD_N"); VDD1 = net("/VDD1"); VDD2 = net("/VDD2")
DDP = net("/DD_P"); DDN = net("/DD_N")
V12 = net("/12V_IN"); V12SW = net("/12V_SW"); V12F = net("/12V_F"); V12D = net("/12V_D")
GATE = net("/PWR_GATE"); ENN = net("/PWR_EN_N"); RVCC = net("/RADIO-VCC")
GND = b.FindNet("GND"); V5 = b.FindNet("/VBUS"); USBDP = b.FindNet("/USB-DP"); USBDN = b.FindNet("/USB-DN")
CC1 = b.FindNet("/CC1"); CC2 = b.FindNet("/CC2")
PTT2X = net("/PTT2_UNUSED"); OUT2 = b.FindNet("/OUT2")

j1 = b.FindFootprintByReference("J1")
for p in j1.Pads():
    n = p.GetNetname()
    if n == "GND": p.SetNet(GNDU)
    elif n == "/VBUS": p.SetNet(VBUSU)
    elif n == "/USB-DP": p.SetNet(UCP)
    elif n == "/USB-DN": p.SetNet(UCN)
for ref, cc in (("R6", CC1), ("R7", CC2)):
    for p in b.FindFootprintByReference(ref).Pads():
        if p.GetNetname() == "GND": p.SetNet(GNDU)
        else: p.SetNet(cc)
for p in b.FindFootprintByReference("R18").Pads():
    if p.GetNetname() == "/RADIO-PTT2": p.SetNet(PTT2X)
# R12 no longer drives the K1 3.5 mm tip; it now drives the power switch gate
for p in b.FindFootprintByReference("R12").Pads():
    if p.GetNetname() == "/RADIO-PTT2": p.SetNet(PTT2X)

# --- 5. zones --------------------------------------------------------------------
ISO_TOP = 59.6; USB_BOT = 55.4
for i in range(b.GetAreaCount()):
    z = b.GetArea(i); o = z.Outline()
    if z.GetNetname() == "/RADIO-PTT2": z.SetNet(RVCC)
    if z.GetNetname() == "GND":
        for k in range(o.TotalVertices()):
            v = o.CVertex(k)
            if abs(mm(v.y) - 80.0) < 0.01: o.SetVertex(k, P(mm(v.x), ISO_TOP))
        z.UnFill()
gnd_layers = sorted(set(b.GetArea(i).GetLayer() for i in range(b.GetAreaCount()) if b.GetArea(i).GetNetname() == "GND" and b.GetArea(i).Outline().TotalVertices() > 4 or b.GetArea(i).GetAssignedPriority() == 3))
def add_zone(netinfo, layer, x0, y0, x1, y1, keepout=False):
    z = pcbnew.ZONE(b); z.SetLayer(layer)
    o = z.Outline(); o.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): o.Append(MM(x), MM(y))
    if keepout:
        z.SetIsRuleArea(True); ls = pcbnew.LSET(); ls.AddLayer(pcbnew.F_Cu); ls.AddLayer(pcbnew.B_Cu); z.SetLayerSet(ls)
        z.SetDoNotAllowCopperPour(True); z.SetDoNotAllowTracks(True); z.SetDoNotAllowVias(True)
        z.SetDoNotAllowPads(False); z.SetDoNotAllowFootprints(False); z.SetZoneName("ISOLATION_BARRIER")
    else:
        z.SetNet(netinfo); z.SetLocalClearance(MM(0.2)); z.SetMinThickness(MM(0.2))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL); z.SetThermalReliefGap(MM(0.25)); z.SetThermalReliefSpokeWidth(MM(0.4))
    b.Add(z); return z
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    add_zone(GNDU, layer, 103.5, 40.0, 119.5, USB_BOT)
add_zone(None, pcbnew.F_Cu, 103.0, USB_BOT + 0.2, 120.0, ISO_TOP - 0.2, keepout=True)

# --- 6. new footprints -------------------------------------------------------------
def add(ref, val, lib, name, x, y, rot, nets, lcsc=""):
    f = pcbnew.FootprintLoad(FPL + lib + ".pretty", name)
    f.SetReference(ref); f.SetValue(val); f.SetPosition(P(x, y)); f.SetOrientationDegrees(rot)
    if ref[0] in "RC" or ref.startswith("FB"): f.Reference().SetVisible(False)
    for p in f.Pads():
        n = nets.get(p.GetNumber())
        if n is not None: p.SetNet(n)
    b.Add(f); return f
R = ("Resistor_SMD", "R_0603_1608Metric"); C = ("Capacitor_SMD", "C_0603_1608Metric")
UX, UY = 113.5, 57.5
add("U3", "ADuM3160BRWZ", "Package_SO", "SOIC-16W_7.5x10.3mm_P1.27mm", UX, UY, -90, {
    "1": VBUSU, "2": GNDU, "3": VDD1, "4": VDD1, "5": VDD1, "6": UDN, "7": UDP, "8": GNDU,
    "9": GND, "10": DDP, "11": DDN, "12": VDD2, "13": VDD2, "14": VDD2, "15": GND, "16": V5})
# vertical 0603: rot 90 -> pad1 bottom? verified by printout below
add("R20", "24R", *R, 110.3, 48.7, 90, {"1": UDP, "2": UCP})
add("R21", "24R", *R, 111.85, 48.7, 90, {"1": UDN, "2": UCN})
add("C21", "100n", *C, 115.4, 48.7, 90, {"1": VDD1, "2": GNDU})
add("C20", "100n", *C, 117.9, 48.7, 90, {"1": VBUSU, "2": GNDU})
add("R22", "24R", *R, 110.3, 65.0, 90, {"2": DDP, "1": USBDP})
add("R23", "24R", *R, 111.85, 65.0, 90, {"2": DDN, "1": USBDN})
add("C23", "100n", *C, 115.4, 65.0, 90, {"2": VDD2, "1": GND})
add("C22", "100n", *C, 117.9, 65.0, 90, {"2": V5, "1": GND})
add("J3", "12V IN / GND / 12V RADIO", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal",
    108.6, 68.9, -90, {"1": V12, "2": GND, "3": V12SW})
add("Q2", "AO3401A", "Package_TO_SOT_SMD", "SOT-23", 114.6, 70.6, 180, {"1": GATE, "2": V12, "3": V12SW})
add("R24", "10K", *R, 115.6, 67.6, 0, {"1": V12, "2": GATE})
add("R25", "10K", *R, 118.2, 69.6, 90, {"1": ENN, "2": GATE})
add("C26", "100n/50V", *C, 113.9, 73.6, 0, {"1": V12SW, "2": GND})
add("FB3", "600R@100MHz", "Inductor_SMD", "L_0603_1608Metric", 113.9, 75.5, 0, {"1": V12, "2": V12F})
add("D5", "B5819W", "Diode_SMD", "D_SOD-123", 115.0, 77.6, 0, {"1": V12D, "2": V12F})
add("Q3", "2N7002", "Package_TO_SOT_SMD", "SOT-23", 117.3, 74.4, 180, {"1": OUT2, "2": GND, "3": ENN})
add("R26", "100K", *R, 118.3, 78.4, 90, {"1": GND, "2": OUT2})
add("C24", "1u/50V", "Capacitor_SMD", "C_0805_2012Metric", 115.6, 80.0, 0, {"1": V12D, "2": GND})
add("U4", "78L05 (SOT-89)", "Package_TO_SOT_SMD", "SOT-89-3", 112.3, 84.0, 0, {"1": V5, "2": GND, "3": V12D})
add("C25", "4.7u/10V/X5R", *C, 113.6, 87.6, 0, {"1": V5, "2": GND})

add("TP1", "RADIO-VCC", "TestPoint", "TestPoint_Pad_D1.0mm", 121.6, 105.7, 0, {"1": RVCC}).Reference().SetVisible(False)
def silk(txt, x, y, size=0.8, rot=0, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(b); t.SetText(txt); t.SetPosition(P(x, y)); t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(MM(size), MM(size))); t.SetTextThickness(MM(0.15)); t.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS: t.SetMirrored(True)
    b.Add(t)
silk("+12V", 114.2, 66.4, 0.8); silk("ISOLATION", 111.5, 57.5 + 0.0, 0.8, layer=pcbnew.B_SilkS)
silk("IN+  GND  RADIO+", 105.0, 72.4, 0.8, 90, layer=pcbnew.B_SilkS)
silk("AIOC v2 (fork)", 111.5, 47.2, 0.8, layer=pcbnew.B_SilkS)
silk("H. van den Brink", 111.5, 48.7, 0.8, layer=pcbnew.B_SilkS)
silk("orig: S. Kueppers", 111.5, 50.2, 0.8, layer=pcbnew.B_SilkS)
u3 = b.FindFootprintByReference("U3"); u3.Reference().SetPosition(P(113.5, 57.5)); u3.Reference().SetTextAngleDegrees(0)
# lock what is left of the original routing so the autorouter leaves it alone
for t in b.GetTracks(): t.SetLocked(True)
b.GetTitleBlock().SetRevision("2.0-draft")
pcbnew.SaveBoard(dst, b)
b2 = pcbnew.LoadBoard(dst)
for ref in ("U3", "R20", "R22", "C20", "J3", "Q2", "U4", "J1", "R6", "D5"):
    f = b2.FindFootprintByReference(ref)
    print(ref, [(p.GetNumber(), p.GetNetname(), round(mm(p.GetPosition().x), 2), round(mm(p.GetPosition().y), 2)) for p in f.Pads()][:18])
