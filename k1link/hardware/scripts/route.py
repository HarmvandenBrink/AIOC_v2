#!/usr/bin/python3
"""Innoshift K1 Link: route the board.   usage: route.py <unrouted.kicad_pcb> <routed.kicad_pcb>
Critical sections (USB-C breakout, buck converter loop, module supply) are placed by hand below; the rest is done by the grid router.
The result is checked afterwards with KiCad's own design-rule check (finish.py)."""
import sys, os, time, pcbnew
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import design as D
from router import Router
BOT = pcbnew.B_Cu; TOP = pcbnew.F_Cu
b = pcbnew.LoadBoard(sys.argv[1])
X0, Y0, X1, Y1 = D.BOARD
r = Router(b, (X0 - 1, Y0 - 1, X1 + 1, Y1 + 1), [(X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)], barriers=[D.ANT_KEEPOUT[:2] + (D.ANT_KEEPOUT[2], Y1 + 1)])
r.keepouts.append((TOP, (103.6, 129.3, 117.4, 146.6)))                 # no top-layer tracks under the radio module
nets = r.nets(); t0 = time.time(); t = r.track; via = r.via

def usb_section():
    """USB-C breakout: both VBUS pads, D+/D- pairs joined at the connector, ESD array in line, CC pull-downs"""
    t("/VBUS_USB", [(106.0, 111.6), (107.35, 111.6)], 0.3); t("/VBUS_USB", [(106.0, 116.4), (107.35, 116.4)], 0.3)
    via("/VBUS_USB", 107.35, 111.6); via("/VBUS_USB", 107.35, 116.4); t("/VBUS_USB", [(107.35, 111.6), (107.35, 116.4)], 0.3, BOT)
    t("/VBUS_USB", [(107.35, 116.4), (112.9, 116.4), (113.5, 115.8), (113.5, 114.0)], 0.3, BOT); via("/VBUS_USB", 113.5, 114.0)
    t("/VBUS_USB", [(112.137, 114.0), (114.475, 114.0)], 0.3)                                                   # ESD array pin 5 and bleeder R30
    t("/USB_DN", [(106.0, 113.25), (104.95, 113.25), (104.95, 114.25), (106.0, 114.25)], 0.2)
    t("/USB_DN", [(106.0, 113.25), (108.4, 113.25), (108.6, 113.05), (112.137, 113.05)], 0.2)
    t("/USB_DP", [(106.0, 113.75), (107.0, 113.75), (107.0, 114.75), (106.0, 114.75)], 0.2)
    t("/USB_DP", [(107.0, 114.75), (108.4, 114.75), (108.6, 114.95), (112.137, 114.95)], 0.2)
    t("GND", [(109.863, 114.0), (108.75, 114.0)], 0.25); via("GND", 108.75, 114.0)
    t("/CC1", [(106.0, 112.75), (104.5, 112.75), (103.9, 112.15), (103.9, 108.0), (104.9, 107.0), (107.675, 107.0)], 0.2)
    t("/CC2", [(106.0, 115.75), (104.5, 115.75), (103.9, 116.35), (103.9, 120.0), (104.9, 121.0), (107.675, 121.0)], 0.2)
def module_section():
    """ESP32 module: supply and ground straight into their capacitors, thermal-pad vias, EN network, BOOT button, LEDs"""
    t("/+3V3", [(119.25, 144.19), (125.3, 144.19)], 0.5)                                                         # pin 2 -> C56, C55, R32
    t("GND", [(119.25, 145.46), (126.9, 145.46), (126.9, 144.475)], 0.5)                                         # pin 1 -> C56, C55, C62
    t("GND", [(120.6, 145.46), (120.6, 146.2)], 0.4); via("GND", 120.6, 146.2); via("GND", 124.95, 145.46)
    t("/EN", [(119.25, 142.92), (126.9, 142.92)], 0.25)
    t("/BOOT", [(101.75, 128.95), (101.75, 125.5)], 0.25)
    for n, x, y in (("/PTT", 114.945, 125.6), ("/VSENSE", 113.675, 124.6), ("/AUX_IN", 112.405, 125.6), ("/PWR_EN", 111.135, 124.6)):   # escapes of the top-row pins, staggered lengths
        t(n, [(x, 127.7), (x, y)], 0.25)
    t("/LED_STATUS", [(109.865, 127.7), (109.865, 126.075)], 0.25); t("/LED_TX", [(108.595, 127.7), (108.595, 126.075)], 0.25)
    t("/LED_TX_A", [(108.595, 124.525), (106.3875, 124.525)], 0.25); t("/LED_STATUS_A", [(109.865, 124.525), (109.865, 122.8), (106.3875, 122.8)], 0.25)
def buck_section():
    """3.3 V buck converter: input capacitors, switch node and bootstrap as short as the parts allow; feedback routed away from the switch node"""
    t("/12V_L", [(154.3875, 103.6), (154.9, 103.6), (155.0, 103.5), (162.85, 103.5)], 0.5)                       # bead -> C24, C47, divider, D7
    t("/VIN_BUCK", [(166.15, 103.4), (167.0, 103.4), (169.4, 105.8), (170.475, 105.8), (170.475, 108.2)], 0.5)   # D7 -> C50
    t("/VIN_BUCK", [(172.3, 109.55), (172.3, 108.6), (170.9, 108.6)], 0.5)                                       # D8 -> C50
    t("/VIN_BUCK", [(170.0, 109.95), (170.0, 108.2)], 0.5); t("/VIN_BUCK", [(170.137, 112.5), (170.137, 110.0)], 0.4)   # C50 - C51 - VIN and EN pins
    t("GND", [(168.0, 109.95), (168.0, 108.2)], 0.5); t("GND", [(167.863, 111.55), (167.863, 109.95)], 0.4)
    t("/BUCK_SW", [(167.863, 112.5), (166.15, 112.5)], 0.5)
    t("/BUCK_BST", [(167.863, 113.45), (167.863, 114.2)], 0.3)
    t("/BUCK_SW", [(167.7, 115.875), (166.15, 115.875), (166.15, 114.0)], 0.3)
    t("/+3V3", [(170.137, 113.45), (170.137, 117.0), (162.45, 117.0), (162.45, 114.0)], 0.25)                      # feedback
    t("/+3V3", [(162.45, 111.4), (160.85, 111.4)], 0.6); t("/+3V3", [(162.45, 113.6), (160.85, 113.6)], 0.6)
usb_section(); module_section(); buck_section()
print("hand-placed sections done")

# ---------------------------------------------------------------- grid router
N = lambda n: n if n == "GND" else "/" + n
pad = r.pad
P12 = [N(n) for n in ("12V_IN", "12V_A", "12V_P", "12V_SW", "12V_OUT")]
CODEC = dict(width=0.2, clr=0.189)                               # 0.4 mm pitch: 0.2 mm tracks at exactly 0.2 mm spacing
def con(net, a, bs, width=0.25, clr=None, via_cost=3.0):
    """connect pad a to the pads bs (or to tracks made earlier under the same key); 'net_xyz' keys keep local groups apart"""
    new = r.connect(N(net.split("_codec")[0]), pad(*a), [pad(*x) for x in bs] + EXTRA.get(net, []), width, clr, via_cost)
    if new is None: r.log.append("FAILED %s %s" % (net, a)); print("FAILED", net, a); return
    EXTRA.setdefault(net, []).extend(new)
EXTRA = {}
# codec: supply pins to their capacitors, reference and signal pins to theirs, ground pins to vias
via("GND", D.CX, D.CY)                                             # ground pad of the codec
con("+3V3_codec", ("U5", "4"), [("C59", "2")], **CODEC); con("+3V3_codec", ("U5", "3"), [("C59", "2")], **CODEC)
con("+3V3A", ("U5", "11"), [("C58", "2")], **CODEC); con("+3V3A", ("C57", "2"), [("C58", "2")], 0.3); con("+3V3A", ("FB12", "2"), [("C57", "2")], 0.3)
for n, a, c in (("DACVREF", "14", "C65"), ("ADCVREF", "15", "C66"), ("VMID", "16", "C67"), ("MIC_N", "17", "C68"), ("MIC_P", "18", "C69"), ("CODEC_OUT", "12", "C64")):
    con(n, ("U5", a), [(c, "2" if c in ("C64", "C65", "C66", "C67") else "1")], **CODEC)
for a in ("5", "10", "20"): r.drop_via("GND", "U5", a, width=0.2, clr=0.189)
con("GND", ("C59", "1"), [("U5", "5")], 0.2, 0.189) if False else None
# digital audio and I2C between module and codec, USB data
for n in ("MCLK_R", "BCLK_R", "I2S_DIN", "I2S_LRCK", "I2S_DOUT", "I2C_SCL", "I2C_SDA"): r.route_net(N(n), 0.2, clr=0.189)
for n in ("I2S_MCLK", "I2S_BCLK", "USB_DN", "USB_DP"): r.route_net(N(n), 0.2)
# 3.3 V distribution: wide trunk from the converter to the module, thinner branches
r.keepouts.append((None, (125.6, 128.6, 143.0, 148.0)))            # keep the supply trunk (Wi-Fi current bursts) away from the codec and its analog parts
con("+3V3", ("C54", "2"), [("C55", "2")], 0.6)
r.keepouts.pop()
for a in (("C59", "2"), ("FB12", "1"), ("R36", "1"), ("R37", "1"), ("R16", "2")): con("+3V3", a, [("C55", "2"), ("C54", "2")], 0.3)
print("codec, bus, supply: %.0f s, failures %d" % (time.time() - t0, len(r.log)))
# 12 V path
for n in P12: r.route_net(n, 1.0, clr=0.25, via_cost=60.0)
r.route_net(N("VBUS_USB"), 0.4)
# everything else, short nets first
def span(n):
    ps = nets[n]; return (max(p.a[2] for p in ps) - min(p.a[0] for p in ps)) + (max(p.a[3] for p in ps) - min(p.a[1] for p in ps))
DONE = set(P12) | {N(n) for n in ("+3V3", "+3V3A", "DACVREF", "ADCVREF", "VMID", "MIC_N", "MIC_P", "CODEC_OUT", "MCLK_R", "BCLK_R", "I2S_DIN", "I2S_LRCK", "I2S_DOUT", "I2C_SCL", "I2C_SDA",
                                    "I2S_MCLK", "I2S_BCLK", "USB_DN", "USB_DP", "VBUS_USB", "GND", "CC1", "CC2", "EN", "BOOT", "LED_STATUS", "LED_TX", "LED_STATUS_A", "LED_TX_A", "12V_L",
                                    "BUCK_SW", "BUCK_BST")}
WIDTH = {N("VIN_BUCK"): 0.5, N("PWR_GATE"): 0.3}
for n in sorted([n for n in nets if n not in DONE and len(nets[n]) > 1], key=span): r.route_net(n, WIDTH.get(n, 0.25))
print("signals: %.0f s, failures %d" % (time.time() - t0, len(r.log)))
# ground: every remaining single-layer ground pad gets a via to the ground plane
SKIP = {("U5", "5"), ("U5", "10"), ("U5", "20"), ("U5", "21"), ("U1", "1"), ("U1", "41"), ("C56", "1"), ("C55", "1"), ("C62", "1"), ("U6", "2"), ("U4", "4"), ("C51", "2")}
for p in nets["GND"]:
    if len(p.layers) == 1 and p.tag not in SKIP: r.drop_via("GND", *p.tag)
r.track("GND", [(131.5, 105.0), (128.0, 105.0)], 1.5)             # solid link between the two ground terminals (radio return current)
# trim the escape stubs of the top-row pins back to the point where the router attached
STALE = []
for tr in b.GetTracks():
    if tr.GetClass() != "PCB_TRACK" or tr.GetNetname() not in ("/PTT", "/VSENSE", "/AUX_IN", "/PWR_EN"): continue
    sx, sy, ex, ey = (pcbnew.ToMM(v) for v in (tr.GetStart().x, tr.GetStart().y, tr.GetEnd().x, tr.GetEnd().y))
    if abs(sy - 127.7) > 0.001 or abs(sx - ex) > 0.001: continue
    me = tr.m_Uuid.AsString(); ys = []
    for o in b.GetTracks():
        if o.m_Uuid.AsString() == me or o.GetNetname() != tr.GetNetname() or o.GetLayer() != TOP or o.GetClass() != "PCB_TRACK": continue
        for p in ((pcbnew.ToMM(o.GetStart().x), pcbnew.ToMM(o.GetStart().y)), (pcbnew.ToMM(o.GetEnd().x), pcbnew.ToMM(o.GetEnd().y))):
            yc = min(max(p[1], ey), sy)                               # nearest point on the stub
            if ((p[0] - sx) ** 2 + (p[1] - yc) ** 2) ** 0.5 < 0.2 and yc < 126.9: ys.append(yc)
    if not ys: STALE.append(tr)                                    # the router went straight to the pad: stub not needed
    elif min(ys) > ey + 0.01: tr.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(sx), pcbnew.FromMM(min(ys))))
for tr in STALE: b.Delete(tr)
import json
st = r.stitch("GND", pitch=2.5)
json.dump(st, open(os.path.splitext(sys.argv[2])[0] + ".stitch.json", "w")); print("stitching vias:", len(st))
print("total: %.0f s" % (time.time() - t0))
for l in r.log: print("  ", l)
pcbnew.SaveBoard(sys.argv[2], b)
