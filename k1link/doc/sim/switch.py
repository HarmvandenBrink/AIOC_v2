#!/usr/bin/python3
"""Radio power switch (AO4407A-like P-FET with Miller capacitor): hot-plug, switch-on inrush and switch-off stress. Runs ngspice."""
import subprocess, re, sys, itertools
TPL = """* radio power switch
.model PFET PMOS (LEVEL=1 VTO={vto} KP=10 LAMBDA=0.01 RD=0.004 RS=0.004)
.model DSCH D (IS=2e-5 RS=0.03 N=1.05)
.model SWM SW (VT=1.5 VH=0.1 RON=0.3 ROFF=100MEG)
Vin in 0 PWL(0 0 1m 0 1.01m {vin})
Rsrc in a 0.15
Lsrc a b 1u
D5 b p DSCH
C41 p c41 {c41}
Rc41 c41 0 0.01
M1 sw g p p PFET W=1 L=1
Cgsi g p 1.8n
Cgdi g sw 0.3n
R24 p g {r24}
C43 p g {cgs}
C42 g sw {cgd}
R25 g en {r25}
R12 en enx 22
S1 enx 0 ctl 0 SWM
Vctl ctl 0 PWL(0 0 60m 0 60.001m 3.3 200m 3.3 200.001m 0)
Rfb sw o1 0.05
Lfb o1 out 1u
Cl out cl {cload}
Rcl cl 0 0.1
Rl out 0 {rload}
.tran 20u 300m 0 20u
.control
run
let vgs = v(g)-v(p)
let iin = (v(in)-v(a))/0.15
let ifet = (v(sw)-v(o1))/0.05
let pm = (v(p)-v(sw))*ifet
meas tran vgs_hot min vgs from=1m to=10m
meas tran vout_hot max v(out) from=1m to=59m
meas tran iin_on max iin from=60m to=199m
meas tran t10 when v(out)=1.2 td=60m rise=1
meas tran t90 when v(out)={v90} td=60m rise=1
meas tran vp_min min v(p) from=60.5m to=199m
meas tran pk_on max pm from=60m to=199m
meas tran e_on integ pm from=60m to=199m
meas tran pk_off max pm from=200m to=299m
meas tran e_off integ pm from=200m to=299m
meas tran tf90 when v(out)={v90} td=200m fall=1
meas tran tf10 when v(out)=1.2 td=200m fall=1
meas tran vgs_on find vgs at=190m
quit
.endc
.end
"""
def run(**kw):
    # design values: R24 = R25 = 10k, C42 (gate-drain) 100n, C43 (gate-source) 10u/50V taken as 7u after tolerance and DC bias,
    # load: battery eliminator with 470 uF at its input drawing 0.1 A (receive)
    p = dict(vto=-2.3, vin=12, c41="10u", cgs="7u", cgd="100n", r24="10k", r25="10k", cload="470u", rload=120); p.update(kw)
    p["v90"] = 0.9 * (p["vin"] - 0.6); open("sw.cir", "w").write(TPL.format(**p))
    out = subprocess.run(["ngspice", "-b", "sw.cir"], capture_output=True, text=True).stdout
    res = {}
    for m in re.finditer(r"^(\w+)\s+=\s+([-+0-9.eE]+)", out, re.M): res[m.group(1)] = float(m.group(2))
    return p, res
cases = [dict(), dict(cgs="10u"), dict(cgs="5u"), dict(vto=-1.7), dict(vto=-3.0), dict(vin=13.8), dict(vin=24, cgs="5u"),
         dict(cload="1000u"), dict(cload="2200u"), dict(rload=8.6), dict(rload=6), dict(cgs="1.4u"), dict(cgs="1.4u", vin=24), dict(cgs="1p")]
print("%-30s %7s %8s %7s %7s %7s %7s %7s %7s %7s %7s %7s" % ("case", "Vgs_hot", "Vout_hot", "I_on_pk", "t_dly", "ramp_ms", "Vp_min", "Pk_on_W", "E_on_mJ", "Pk_offW", "E_offmJ", "fall_ms"))
for c in cases:
    p, r = run(**c)
    name = ",".join("%s=%s" % kv for kv in c.items()) or "nominal"
    ramp = (r.get("t90", float("nan")) - r.get("t10", float("nan"))) * 1e3; dly = (r.get("t10", float("nan")) - 0.06) * 1e3
    fall = (r.get("tf10", float("nan")) - r.get("tf90", float("nan"))) * 1e3
    print("%-30s %7.2f %8.2f %7.2f %7.2f %7.2f %7.2f %7.2f %7.2f %7.2f %7.2f %7.2f" % (name[:30], r.get("vgs_hot", 0), r.get("vout_hot", 0), r.get("iin_on", 0), dly, ramp, r.get("vp_min", 0),
          r.get("pk_on", 0), r.get("e_on", 0) * 1e3, r.get("pk_off", 0), r.get("e_off", 0) * 1e3, fall), " Vgs_on=%.2f" % r.get("vgs_on", 0))
