> **Superseded.** This draft (an AIOC with USB isolation, 12 V supply and a radio power switch, for use with a Raspberry Pi)
> is no longer developed. The stand-alone [Innoshift K1 Link](../../k1link/README.md) replaces it. The files stay here for
> reference; the board was never built.

# AIOC v2 hardware (draft)

Derived from the original [AIOC by Simon Küppers](https://github.com/skuep/AIOC) (`kicad/k1-aioc`, hardware 1.2).
The original project files are untouched. This variant is meant for a fixed, remotely operated station.

**Status: draft. This board has not been built or tested. Review it before ordering.**

![Top, bottom and assembly view](../../doc/images/v2/k1-aioc-v2-overview.png)

Schematic: [k1-aioc-v2-schematic.pdf](../../doc/images/v2/k1-aioc-v2-schematic.pdf). The new circuit is on the right half of the sheet and is connected by net labels.

## What changed

| Change | How |
| --- | --- |
| Galvanic isolation between computer and radio | ADuM3160 full-speed USB isolator (U3) between the USB-C connector and the STM32. About 3.8 mm copper-free gap on both layers. |
| Supply of the radio side | 12 V on J3, 78L05 (U4) feeds the existing 3.3 V regulator. The USB side only powers its half of the isolator. |
| Radio power switch | P-FET Q2 switches 12 V from J3 pin 1 to J3 pin 3. Driven by OUT2 (PA0) through Q3, so CM108 GPIO4 high = radio on. Off after reset. |
| RF | The isolator removes the USB cable as antenna counterpoise, which is the EMI problem described in the original README. Ferrite FB3 and capacitors on the 12 V input. |
| K1 3.5 mm tip | No longer connected to PTT2. It is only a solder land (TP1). R18 is not mounted. Radios that need the second PTT are not supported by this variant. |

Board size is 21 x 71.5 mm (original: 21 x 31.5 mm). The K1 plug side is unchanged.

## Things you must know before building

- **12 V is required.** Without 12 V on J3 the radio side is unpowered and the board does not show up on USB. This includes the first firmware flash over DFU.
- **The radio is off by default.** Software has to set CM108 GPIO4 (see `pi/`). Use a 12 V battery eliminator for the radio on J3 pin 3 and GND.
- **Add an external fuse** (3 A) in the 12 V lead. There is no reverse-polarity protection in the radio path, and the switch is sized for about 2 A.
- The isolation is functional (ground loops, RF). It is not a safety barrier.
- The standard AIOC firmware (1.4 or newer) should work unchanged, because OUT2 follows CM108 GPIO4 by default. This has not been verified on hardware.

## Verification done

- KiCad 7 DRC: 0 unconnected items, no clearance or short-circuit errors. The remaining reports (hole clearance inside the USB-C footprint, thermal reliefs, solder-mask bridges on the plug lands, two courtyard overlaps) are also present in the original board.
- Schematic netlist and PCB pad nets were compared pad by pad: identical.
- Not done: electrical test, signal integrity of the USB pair, thermal check, assembly check at JLCPCB.

## Production files (`jlcpcb/production_files`)

- `GERBER-k1-aioc-v2.zip`: Gerbers and drill files. PCB thickness 1.2 mm as for the original. The V-score layer of the original panel is not included.
- `BOM-k1-aioc-v2.csv`, `CPL-k1-aioc-v2.csv`: assembly, top side only.
  - LCSC numbers ending in `?` come from memory and must be checked.
  - No LCSC number yet for: ADuM3160BRWZ (U3), 78L05 in SOT-89 (U4), 24 R 0603 (R20-R23), 1 uF/50 V 0805 (C24). Pick them in the JLCPCB parts dialog.
  - Check the rotation of U3, U4, Q2, Q3 and D5 in the JLCPCB placement preview.
- Hand soldering: J3 (3-pin 3.5 mm screw terminal), the two TRS plugs as for the original, optionally J2.

## How the files were made

The layout was generated with scripts in `scripts/` using KiCad 7 (`pcbnew` Python API):
`build_pcb.py` (placement, nets, zones) -> `route_v2.py` + `router.py` (small grid router for the new nets) -> `fill_drc.py` (zone fill and DRC), `build_sch.py` (schematic), `cmp_net.py` (netlist check), `make_production.py` (BOM/CPL).
Open the project in KiCad 7 or newer to continue by hand. The routing of the new section is correct by rule check but not pretty.
