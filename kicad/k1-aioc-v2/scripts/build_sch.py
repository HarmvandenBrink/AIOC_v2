#!/usr/bin/python3
"""AIOC v2 schematic update: moves the USB connector into an isolated section and adds supply + radio power switch."""
import sys, re, uuid
src, dst = sys.argv[1], sys.argv[2]
SYMDIR = "/usr/share/kicad/symbols/"

def parse(text):
    tok = re.findall(r'"(?:\\.|[^"\\])*"|\(|\)|[^\s()"]+', text)
    def rd(i):
        lst = []
        while i < len(tok):
            t = tok[i]
            if t == '(':
                sub, i = rd(i + 1); lst.append(sub)
            elif t == ')': return lst, i + 1
            else: lst.append(t); i += 1
        return lst, i
    return rd(0)[0][0]
def ser(n, ind=0):
    if isinstance(n, str): return n
    flat = "(" + " ".join(ser(c) for c in n) + ")"
    if len(flat) < 110 or not any(isinstance(c, list) for c in n): return flat
    out = "(" + " ".join(c for c in n if isinstance(c, str) and n.index(c) == 0)
    head = True; parts = []
    for i, c in enumerate(n):
        if i == 0: continue
        if isinstance(c, str) and head: out += " " + c
        else: head = False; parts.append("  " * (ind + 1) + ser(c, ind + 1))
    return out + "\n" + "\n".join(parts) + "\n" + "  " * ind + ")"
def q(s): return '"%s"' % s
def uq(s): return s[1:-1] if s.startswith('"') else s
def find(n, key): return [c for c in n if isinstance(c, list) and c and c[0] == key]
def U(): return str(uuid.uuid4())

root = parse(open(src).read())
libsyms = find(root, "lib_symbols")[0]
root_uuid = find(root, "uuid")[0][1]

def lib_load(libfile, name, as_id):
    """copy a symbol from a KiCad library into lib_symbols (resolving 'extends')"""
    lib = parse(open(SYMDIR + libfile).read())
    syms = {uq(s[1]): s for s in find(lib, "symbol")}
    s = syms[name]; ext = find(s, "extends")
    if ext:
        base = syms[uq(ext[0][1])]
        new = ["symbol", q(as_id)] + [c for c in base[2:] if not (isinstance(c, list) and c[0] == "property")]
        new[2:2] = [c for c in s if isinstance(c, list) and c[0] == "property"]
        for c in new:
            if isinstance(c, list) and c[0] == "symbol": c[1] = q(uq(c[1]).replace(uq(base[1]), name, 1))
        s = new
    else:
        s = ["symbol", q(as_id)] + s[2:]
    libsyms.append(s); return s

ADUM = parse('''(symbol "aioc:ADuM3160" (in_bom yes) (on_board yes)
  (property "Reference" "U" (id 0) (at 0 13.97 0) (effects (font (size 1.27 1.27))))
  (property "Value" "ADuM3160" (id 1) (at 0 -13.97 0) (effects (font (size 1.27 1.27))))
  (property "Footprint" "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm" (id 2) (at 0 -16.51 0) (effects (font (size 1.27 1.27)) hide))
  (property "Datasheet" "https://www.analog.com/media/en/technical-documentation/data-sheets/ADuM3160.pdf" (id 3) (at 0 0 0) (effects (font (size 1.27 1.27)) hide))
  (symbol "ADuM3160_0_1" (rectangle (start -10.16 12.7) (end 10.16 -12.7) (stroke (width 0.254) (type default) (color 0 0 0 0)) (fill (type background)))
    (polyline (pts (xy 0 12.7) (xy 0 -12.7)) (stroke (width 0.254) (type dash) (color 0 0 0 0)) (fill (type none))))
  (symbol "ADuM3160_1_1"
    (pin power_in line (at -12.7 10.16 0) (length 2.54) (name "VBUS1" (effects (font (size 1.27 1.27)))) (number "1" (effects (font (size 1.27 1.27)))))
    (pin power_in line (at -12.7 -10.16 0) (length 2.54) (name "GND1" (effects (font (size 1.27 1.27)))) (number "2" (effects (font (size 1.27 1.27)))))
    (pin power_out line (at -12.7 7.62 0) (length 2.54) (name "VDD1" (effects (font (size 1.27 1.27)))) (number "3" (effects (font (size 1.27 1.27)))))
    (pin input line (at -12.7 5.08 0) (length 2.54) (name "PDEN" (effects (font (size 1.27 1.27)))) (number "4" (effects (font (size 1.27 1.27)))))
    (pin input line (at -12.7 2.54 0) (length 2.54) (name "SPU" (effects (font (size 1.27 1.27)))) (number "5" (effects (font (size 1.27 1.27)))))
    (pin bidirectional line (at -12.7 -2.54 0) (length 2.54) (name "UD-" (effects (font (size 1.27 1.27)))) (number "6" (effects (font (size 1.27 1.27)))))
    (pin bidirectional line (at -12.7 -5.08 0) (length 2.54) (name "UD+" (effects (font (size 1.27 1.27)))) (number "7" (effects (font (size 1.27 1.27)))))
    (pin passive line (at -12.7 -7.62 0) (length 2.54) (name "GND1" (effects (font (size 1.27 1.27)))) (number "8" (effects (font (size 1.27 1.27)))))
    (pin passive line (at 12.7 -7.62 180) (length 2.54) (name "GND2" (effects (font (size 1.27 1.27)))) (number "9" (effects (font (size 1.27 1.27)))))
    (pin bidirectional line (at 12.7 -5.08 180) (length 2.54) (name "DD+" (effects (font (size 1.27 1.27)))) (number "10" (effects (font (size 1.27 1.27)))))
    (pin bidirectional line (at 12.7 -2.54 180) (length 2.54) (name "DD-" (effects (font (size 1.27 1.27)))) (number "11" (effects (font (size 1.27 1.27)))))
    (pin input line (at 12.7 2.54 180) (length 2.54) (name "PIN" (effects (font (size 1.27 1.27)))) (number "12" (effects (font (size 1.27 1.27)))))
    (pin input line (at 12.7 5.08 180) (length 2.54) (name "SPD" (effects (font (size 1.27 1.27)))) (number "13" (effects (font (size 1.27 1.27)))))
    (pin power_out line (at 12.7 7.62 180) (length 2.54) (name "VDD2" (effects (font (size 1.27 1.27)))) (number "14" (effects (font (size 1.27 1.27)))))
    (pin power_in line (at 12.7 -10.16 180) (length 2.54) (name "GND2" (effects (font (size 1.27 1.27)))) (number "15" (effects (font (size 1.27 1.27)))))
    (pin power_in line (at 12.7 10.16 180) (length 2.54) (name "VBUS2" (effects (font (size 1.27 1.27)))) (number "16" (effects (font (size 1.27 1.27)))))))''')
libsyms.append(ADUM)
lib_load("Transistor_FET.kicad_sym", "AO3401A", "Transistor_FET:AO3401A")
lib_load("Transistor_FET.kicad_sym", "2N7002", "Transistor_FET:2N7002")
lib_load("Regulator_Linear.kicad_sym", "L78L05_SOT89", "Regulator_Linear:L78L05_SOT89")
lib_load("Device.kicad_sym", "D_Schottky", "Device:D_Schottky")
lib_load("Connector.kicad_sym", "Screw_Terminal_01x03", "Connector:Screw_Terminal_01x03")
lib_load("Connector.kicad_sym", "TestPoint", "Connector:TestPoint")
LIB = {uq(s[1]): s for s in find(libsyms, "symbol")}

def pins(lib_id):
    out = []
    for sub in find(LIB[lib_id], "symbol"):
        for p in find(sub, "pin"):
            at = find(p, "at")[0]
            out.append((uq(find(p, "number")[0][1]), uq(find(p, "name")[0][1]), float(at[1]), float(at[2]), int(float(at[3]))))
    return out

# ---- remove the old USB connector area -------------------------------------------------
def inside(x, y): return (30 <= x <= 80 and 36 <= y <= 80) or (30 <= x <= 71.2 and 25 <= y < 36)
def pts_of(item):
    if item[0] == "wire": return [(float(p[1]), float(p[2])) for p in find(find(item, "pts")[0], "xy")]
    at = find(item, "at")
    return [(float(at[0][1]), float(at[0][2]))] if at else []
removed = {}; keep = []
for it in root:
    if isinstance(it, list) and it[0] in ("wire", "label", "junction", "no_connect", "symbol") and it[0] != "lib_symbols":
        p = pts_of(it)
        if p and all(inside(x, y) for x, y in p):
            if it[0] == "symbol":
                ref = [uq(c[2]) for c in find(it, "property") if uq(c[1]) == "Reference"][0]
                removed[find(it, "uuid")[0][1]] = (ref, it)
            continue
    keep.append(it)
root[:] = keep
print("removed symbols:", sorted(r for r, _ in removed.values()))
inst = find(root, "symbol_instances")[0]
inst[:] = [c for c in inst if not (isinstance(c, list) and c[0] == "path" and uq(c[1]).strip("/") in removed)]
old = {r: s for r, s in removed.values()}
def prop(sym, name): return [uq(c[2]) for c in find(sym, "property") if uq(c[1]) == name][0]

# ---- helpers to add things --------------------------------------------------------------
new_items = []; pwr_n = [900]
def label(name, x, y, ang):
    j = "right bottom" if ang in (180, 270) else "left bottom"
    new_items.append(parse('(label "%s" (at %.2f %.2f %d) (effects (font (size 1.27 1.27)) (justify %s)) (uuid %s))' % (name, x, y, ang, j, U())))
def nc(x, y): new_items.append(parse('(no_connect (at %.2f %.2f) (uuid %s))' % (x, y, U())))
def text(t, x, y, size=1.5): new_items.append(parse('(text "%s" (at %.2f %.2f 0) (effects (font (size %.2f %.2f)) (justify left bottom)) (uuid %s))' % (t, x, y, size, size, U())))
def place(lib_id, ref, value, fp, x, y, nets, lcsc=None, hide_fp=True):
    u = U(); ps = pins(lib_id)
    s = '(symbol (lib_id "%s") (at %.2f %.2f 0) (unit 1) (in_bom yes) (on_board yes) (uuid %s)' % (lib_id, x, y, u)
    s += ' (property "Reference" "%s" (id 0) (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) (justify left)%s))' % (ref, x + 2.0, y - 1.3, " hide" if ref.startswith("#") else "")
    s += ' (property "Value" "%s" (id 1) (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) (justify left)))' % (value, x + 2.0, y + 1.3)
    s += ' (property "Footprint" "%s" (id 2) (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))' % (fp, x, y)
    s += ' (property "Datasheet" "~" (id 3) (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))' % (x, y)
    if lcsc is not None: s += ' (property "LCSC" "%s" (id 4) (at %.2f %.2f 0) (effects (font (size 1.27 1.27)) hide))' % (lcsc, x, y)
    for num in sorted(set(p[0] for p in ps)): s += ' (pin "%s" (uuid %s))' % (num, U())
    s += ')'
    new_items.append(parse(s))
    inst.append(parse('(path "/%s" (reference "%s") (unit 1) (value "%s") (footprint "%s"))' % (u, ref, value, fp)))
    done = set()
    for num, name, px, py, ang in ps:
        ex, ey = x + px, y - py
        n = nets.get(num, nets.get(name))
        if (round(ex, 2), round(ey, 2), n) in done: continue
        done.add((round(ex, 2), round(ey, 2), n))
        if n is None: nc(ex, ey)
        elif n in ("GND", "+3V3"):
            pwr_n[0] += 1
            place("power:" + n, "#PWR0%d" % pwr_n[0], n, "", ex, ey, {"1": "__self__"})
        elif n == "__self__": pass
        else: label(n, ex, ey, {0: 180, 180: 0, 90: 270, 270: 90}[ang])
R = "Resistor_SMD:R_0603_1608Metric"; C = "Capacitor_SMD:C_0603_1608Metric"

# FB2 input is now the isolated +5 V rail
label("VBUS", 71.12, 33.02, 180)
# rename the unused second PTT net (R12/R18 no longer reach the K1 plug)
for it in root:
    if isinstance(it, list) and it[0] == "label" and uq(it[1]) == "RADIO-PTT2": it[1] = q("PTT2_UNUSED")
for it in root:
    if isinstance(it, list) and it[0] == "symbol":
        for c in find(it, "property"):
            if uq(c[1]) == "Reference" and uq(c[2]) == "R18":
                for d in find(it, "property"):
                    if uq(d[1]) == "Value": d[2] = q("N.M.")
                    if uq(d[1]) == "LCSC": d[2] = q("")
for c in inst:
    if isinstance(c, list) and c[0] == "path" and uq(find(c, "reference")[0][1]) == "R18": find(c, "value")[0][1] = q("N.M.")

# ---- new circuit (right half of an A3 sheet), every pin carries a net label --------------
X = 315
text("AIOC v2: ISOLATED USB (USB side, ground GNDU)", X - 12, 22, 2.0)
j1 = old["J1"]
place("Connector:USB_C_Receptacle_USB2.0", "J1", prop(j1, "Value"), prop(j1, "Footprint"), X + 5, 50,
      {"VBUS": "VBUS_USB", "GND": "GNDU", "SHIELD": "GNDU", "CC1": "CC1", "CC2": "CC2", "D+": "UC_P", "D-": "UC_N"}, lcsc=prop(j1, "LCSC"))
place("Device:R", "R6", "5.1K", R, X + 50, 40, {"1": "GNDU", "2": "CC1"}, lcsc="C23186")
place("Device:R", "R7", "5.1K", R, X + 68, 40, {"1": "GNDU", "2": "CC2"}, lcsc="C23186")
place("Device:R", "R20", "24R", R, X + 50, 62, {"1": "UD_P", "2": "UC_P"}, lcsc="")
place("Device:R", "R21", "24R", R, X + 68, 62, {"1": "UD_N", "2": "UC_N"}, lcsc="")
place("Device:C", "C20", "100n", C, X + 50, 84, {"1": "VBUS_USB", "2": "GNDU"}, lcsc="C14663")
place("Device:C", "C21", "100n", C, X + 68, 84, {"1": "VDD1", "2": "GNDU"}, lcsc="C14663")
text("ISOLATION BARRIER (ADuM3160, full speed) - left: USB/Pi side, right: radio side", X - 12, 92, 1.5)
place("aioc:ADuM3160", "U3", "ADuM3160BRWZ", "Package_SO:SOIC-16W_7.5x10.3mm_P1.27mm", X + 30, 110,
      {"1": "VBUS_USB", "2": "GNDU", "3": "VDD1", "4": "VDD1", "5": "VDD1", "6": "UD_N", "7": "UD_P", "8": "GNDU",
       "9": "GND", "10": "DD_P", "11": "DD_N", "12": "VDD2", "13": "VDD2", "14": "VDD2", "15": "GND", "16": "VBUS"}, lcsc="")
text("RADIO SIDE (isolated): USB data, +5V rail from 12 V", X - 12, 130, 2.0)
place("Device:R", "R22", "24R", R, X, 142, {"1": "USB-DP", "2": "DD_P"}, lcsc="")
place("Device:R", "R23", "24R", R, X + 18, 142, {"1": "USB-DN", "2": "DD_N"}, lcsc="")
place("Device:R", "R1", "1.5K", R, X + 36, 142, {"1": "+3V3", "2": "USB-DP"}, lcsc="C22843")
place("Device:C", "C22", "100n", C, X + 54, 142, {"1": "GND", "2": "VBUS"}, lcsc="C14663")
place("Device:C", "C23", "100n", C, X + 72, 142, {"1": "GND", "2": "VDD2"}, lcsc="C14663")
text("12 V INPUT, 5 V REGULATOR AND RADIO POWER SWITCH (OUT2 / CM108 GPIO4 high = radio on)", X - 12, 158, 1.5)
place("Connector:Screw_Terminal_01x03", "J3", "12V IN / GND / 12V RADIO", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_PT-1,5-3-3.5-H_1x03_P3.50mm_Horizontal",
      X + 5, 172, {"1": "12V_IN", "2": "GND", "3": "12V_SW"})
place("Device:FerriteBead", "FB3", "600R@100MHz", "Inductor_SMD:L_0603_1608Metric", X + 28, 170, {"1": "12V_IN", "2": "12V_F"}, lcsc="C1002")
place("Device:D_Schottky", "D5", "B5819W", "Diode_SMD:D_SOD-123", X + 50, 170, {"1": "12V_D", "2": "12V_F"}, lcsc="")
place("Device:C", "C24", "1u/50V", "Capacitor_SMD:C_0805_2012Metric", X + 68, 170, {"1": "12V_D", "2": "GND"}, lcsc="")
place("Regulator_Linear:L78L05_SOT89", "U4", "78L05 (SOT-89)", "Package_TO_SOT_SMD:SOT-89-3", X + 20, 192, {"1": "VBUS", "2": "GND", "3": "12V_D"}, lcsc="")
place("Device:C", "C25", "4.7u/10V/X5R", C, X + 50, 192, {"1": "VBUS", "2": "GND"}, lcsc="C19666")
place("Transistor_FET:AO3401A", "Q2", "AO3401A", "Package_TO_SOT_SMD:SOT-23", X + 5, 214, {"1": "PWR_GATE", "2": "12V_IN", "3": "12V_SW"}, lcsc="")
place("Device:R", "R24", "10K", R, X + 28, 214, {"1": "12V_IN", "2": "PWR_GATE"}, lcsc="")
place("Device:R", "R25", "10K", R, X + 46, 214, {"1": "PWR_EN_N", "2": "PWR_GATE"}, lcsc="")
place("Device:C", "C26", "100n/50V", C, X + 64, 214, {"1": "12V_SW", "2": "GND"}, lcsc="")
place("Transistor_FET:2N7002", "Q3", "2N7002", "Package_TO_SOT_SMD:SOT-23", X + 5, 236, {"1": "OUT2", "2": "GND", "3": "PWR_EN_N"}, lcsc="")
place("Device:R", "R26", "100K", R, X + 28, 236, {"1": "GND", "2": "OUT2"}, lcsc="")
place("Connector:TestPoint", "TP1", "RADIO-VCC", "TestPoint:TestPoint_Pad_D1.0mm", X + 50, 238, {"1": "RADIO-VCC"})
text("TP1: K1 3.5 mm tip land (radio +V), no longer driven by PTT2. R18 not mounted.", X + 40, 248, 1.2)

for it in root:
    if isinstance(it, list) and it[0] == "paper": it[1] = q("A3")
    if isinstance(it, list) and it[0] == "title_block":
        for c in it:
            if isinstance(c, list) and c[0] == "rev": c[1] = q("2.0-draft")
            if isinstance(c, list) and c[0] == "title": c[1] = q("All-In-One-Cable (AIOC) v2 - isolated, remote station fork")
i = root.index(inst)
root[i:i] = new_items
open(dst, "w").write("\n".join(["(" + root[0] + " " + " ".join(ser(c) for c in root[1:3])] + [ "  " + ser(c, 1) for c in root[3:]]) + "\n)\n")
