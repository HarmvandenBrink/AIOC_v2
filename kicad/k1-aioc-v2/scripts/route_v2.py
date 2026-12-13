#!/usr/bin/python3
import sys, pcbnew
import os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from router import Router
b = pcbnew.LoadBoard(sys.argv[1]); r = Router(b)
J = "J1"
# USB (non-isolated) side
r.route("/UC_P", [("R20", "2"), (J, "B6"), (J, "A6")], 0.2)
r.route("/UC_N", [("R21", "2"), (J, "A7"), (J, "B7")], 0.2)
r.route("/UD_P", [("U3", "7"), ("R20", "1")], 0.25)
r.route("/UD_N", [("U3", "6"), ("R21", "1")], 0.25)
r.route("/VBUS_USB", [("U3", "1"), ("C20", "1"), (J, "A4"), (J, "A9")], 0.4)
r.route("/CC2", [("R7", "2"), (J, "B5")], 0.2)
r.route("/CC1", [("R6", "2"), (J, "A5")], 0.2)
r.route("/VDD1", [("U3", "3"), ("U3", "4"), ("U3", "5"), ("C21", "1")], 0.3)
# isolated side
r.route("/DD_P", [("U3", "10"), ("R22", "2")], 0.25)
r.route("/DD_N", [("U3", "11"), ("R23", "2")], 0.25)
r.route("/VDD2", [("U3", "14"), ("U3", "13"), ("U3", "12"), ("C23", "2")], 0.3)
r.route("/12V_IN", [("J3", "1"), ("Q2", "2"), ("R24", "1"), ("FB3", "1")], 1.0, clr=0.25)
r.route("/12V_SW", [("J3", "3"), ("Q2", "3"), ("C26", "1")], 1.0, clr=0.25)
r.route("/12V_F", [("FB3", "2"), ("D5", "2")], 0.4)
r.route("/12V_D", [("D5", "1"), ("C24", "1"), ("U4", "3")], 0.4)
r.route("/PWR_GATE", [("Q2", "1"), ("R24", "2"), ("R25", "2")], 0.25)
r.route("/VBUS", [("U3", "16"), ("C22", "2"), ("U4", "1"), ("C25", "1"), ("FB2", "2")], 0.4)
r.route("/USB-DP", [("R1", "2"), ("R22", "1")], 0.25, seed_all=True)
r.route("/USB-DN", [("U2", "32"), ("R23", "1")], 0.25, seed_all=True)
r.route("/PWR_EN_N", [("Q3", "3"), ("R25", "1")], 0.25)
r.route("/PTT2_UNUSED", [("R12", "1"), ("R18", "1")], 0.25)
r.route("GND", [("C7", "2"), ("U2", "23")], 0.25, seed_all=True)
r.route("/OUT2", [("R10", "1"), ("Q3", "1"), ("R26", "2")], 0.25, seed_all=True)
print("LOG", r.log)
pcbnew.SaveBoard(sys.argv[2], b)
