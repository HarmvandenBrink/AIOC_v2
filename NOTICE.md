# Origin, credits and licences

## This repository is a fork

This repository is a fork of the **AIOC ("All-In-One-Cable") by Simon Küppers (skuep)**:
<https://github.com/skuep/AIOC>. The AIOC concept, its hardware design and its firmware are his work and that of the
contributors to the original project.

The original is published under the MIT licence, `Copyright (c) 2022 Simon Kueppers` ([LICENSE.md](LICENSE.md)). That file
is kept unchanged, and it keeps applying to everything that comes from the original. The MIT licence allows use, changes
and redistribution on one condition: the copyright notice and the licence text stay with every copy or substantial part.
It does not require changes to be published, and it does not make additions fall under any other terms.

## What this fork adds

| Part | What it is | Relation to the original | Licence |
|---|---|---|---|
| [`k1link/`](k1link/README.md) | Innoshift K1 Link: stand-alone Wi-Fi board (ESP32-S3 and ES8311) with its own firmware | New design. Only the radio interface (PTT transistor, serial lines that share the PTT contact, the K1 pin assignment) follows the AIOC schematic | MIT, `Copyright (c) 2026 Innoshift B.V.`, with the AIOC notice for the interface part ([k1link/LICENSE](k1link/LICENSE)) |
| [`pi/`](pi/README.md) | Raspberry Pi gateway for an AIOC | New software; talks to the unmodified AIOC firmware | MIT, `Copyright (c) 2026 Innoshift B.V.` |
| [`kicad/k1-aioc-v2/`](kicad/k1-aioc-v2/README.md) | Earlier draft: AIOC with USB isolation and radio power switch. Superseded by `k1link/` | Derived from the AIOC KiCad files | MIT, original notice plus `Copyright (c) 2026 Innoshift B.V.` for the changes |
| `README.md`, `kicad/library/aioc.kicad_sym` | Fork notice at the top; one added symbol (ADuM3160) | Changed original files | MIT, as the original |

All other files are the original AIOC files, unchanged.

## Third-party material

None of the following is relicensed here; each keeps its own terms.

| Material | Where it is used | Licence | What that asks |
|---|---|---|---|
| KiCad symbol and footprint libraries | Footprints and symbols inside the KiCad files | CC BY-SA 4.0 with the KiCad library exception | The exception lifts the share-alike condition for designs made with the libraries, so the boards here stay MIT |
| ESP-IDF, including FreeRTOS, lwIP and Mbed TLS | Built into the K1 Link firmware; not copied into this repository | Apache-2.0 (ESP-IDF; Mbed TLS, which can also be taken under GPL-2.0-or-later), MIT (FreeRTOS), BSD-style (lwIP) | When you hand out a compiled firmware file, add the licence texts and notices of these components |
| `espressif/es8311` (from esp-bsp), `espressif/mdns` (from esp-protocols) | Downloaded by the K1 Link firmware build | Apache-2.0 | As above |
| TinyUSB | Submodule of the original AIOC firmware | MIT | Unchanged |
| STM32 HAL and CMSIS files | Original AIOC firmware | ST's terms as stated in those files; CMSIS under Apache-2.0 | Unchanged |
| aiohttp; ALSA utilities | Installed on the Raspberry Pi by `pi/install.sh`; not part of this repository | Apache-2.0; GPL-2.0 (run as separate programs) | Nothing for this repository |

Only source and design files are published here. No compiled firmware is included.

## Names

"Baofeng", "Kenwood" and other product names are used only to say what the hardware connects to. "Innoshift" and its logo
belong to Innoshift B.V.; the MIT licence on the design does not include permission to use the name or logo for other products.
