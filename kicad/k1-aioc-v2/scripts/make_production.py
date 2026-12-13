#!/usr/bin/python3
"""Create JLCPCB BOM/CPL for AIOC v2 from the board + schematic. Run from kicad/k1-aioc-v2."""
import pcbnew, re, csv, collections
b = pcbnew.LoadBoard("k1-aioc-v2.kicad_pcb"); mm = pcbnew.ToMM
lcsc = {}
for row in csv.DictReader(open("../k1-aioc/jlcpcb/production_files/BOM-k1-aioc.csv")):   # LCSC numbers of the original design
    for ref in row["Designator"].split(","): lcsc[ref] = row["LCSC"]
for ref, same_as in {"C20": "C3", "C21": "C3", "C22": "C3", "C23": "C3", "C25": "C4", "C26": "C3", "FB3": "FB1"}.items(): lcsc[ref] = lcsc[same_as]
# LCSC numbers for the new parts. Marked '?' = taken from memory, verify before ordering.
NEW = {"Q2": "C15127?", "Q3": "C8545?", "D5": "C8598?", "R24": "C25804?", "R25": "C25804?", "R26": "C25803?"}
lcsc.update({k: v for k, v in NEW.items()})
# rotation corrections between KiCad footprint orientation and JLCPCB tape orientation (existing ones taken from the original CPL)
ROT = {"U1": 270, "U2": -90, "U3": 270, "U4": 180, "Q2": 180, "Q3": 180}
SKIP = ("H", "TP", "REF", "J2", "J3")   # not machine placed
groups = collections.OrderedDict(); cpl = []
for f in sorted(b.GetFootprints(), key=lambda f: (re.sub(r"\d", "", f.GetReference()), int(re.sub(r"\D", "", f.GetReference()) or 0))):
    ref = f.GetReference(); val = f.GetValue(); pkg = str(f.GetFPID().GetLibItemName())
    if ref.startswith(SKIP) or f.IsFlipped() or val == "N.M.": continue
    groups.setdefault((val, pkg, lcsc.get(ref, "")), []).append(ref)
    p = f.GetPosition(); rot = (f.GetOrientationDegrees() + ROT.get(ref, 0)) % 360
    if rot > 180: rot -= 360
    cpl.append([ref, val, pkg, round(mm(p.x), 3), round(-mm(p.y), 3), rot, "top"])
with open("jlcpcb/production_files/BOM-k1-aioc-v2.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["Comment", "Designator", "Footprint", "LCSC"])
    for (val, pkg, l), refs in groups.items(): w.writerow([val, ",".join(refs), pkg, l])
with open("jlcpcb/production_files/CPL-k1-aioc-v2.csv", "w", newline="") as fh:
    w = csv.writer(fh); w.writerow(["Designator", "Val", "Package", "Mid X", "Mid Y", "Rotation", "Layer"]); w.writerows(cpl)
print(len(cpl), "placements,", len(groups), "BOM lines")
