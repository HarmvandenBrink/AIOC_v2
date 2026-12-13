import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
for t in b.GetTracks(): t.SetLocked(False)
f = pcbnew.ZONE_FILLER(b); f.Fill(b.Zones())
pcbnew.SaveBoard(sys.argv[2], b)
b = pcbnew.LoadBoard(sys.argv[2])
pcbnew.WriteDRCReport(b, sys.argv[3], pcbnew.EDA_UNITS_MILLIMETRES, True)
