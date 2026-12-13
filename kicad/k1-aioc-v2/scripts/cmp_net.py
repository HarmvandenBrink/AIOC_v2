import sys, re, pcbnew
net = open(sys.argv[1]).read()
sch = {}
for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]*)"\)(.*?)(?=\(net \(code|\Z)', net, re.S):
    for n in re.finditer(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)):
        sch[(n.group(1), n.group(2))] = m.group(1)
b = pcbnew.LoadBoard(sys.argv[2]); pcb = {}
for f in b.GetFootprints():
    for p in f.Pads():
        if p.GetNumber(): pcb[(f.GetReference(), p.GetNumber())] = p.GetNetname()
bad = 0
for k in sorted(set(sch) | set(pcb)):
    s, p = sch.get(k), pcb.get(k)
    if s is None and (p or "").startswith("unconnected"): continue
    if p is None and (s or "").startswith("unconnected"): continue
    if s is not None and p is not None and (s == p or (s.startswith("unconnected") and p.startswith("unconnected")) or (s.startswith("Net-(") and p.startswith("Net-("))): continue
    if s is not None and s.startswith("unconnected") and p == "": continue
    bad += 1; print("MISMATCH", k, "sch:", s, "pcb:", p)
print("pads compared:", len(set(sch) | set(pcb)), "mismatches:", bad)
