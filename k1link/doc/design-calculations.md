# Innoshift K1 Link rev 1: design calculations

What was calculated or simulated for the board, with the numbers. Nothing here has been measured: the board has not been
built. Part numbers refer to the [schematic](innoshift-k1-link-schematic.pdf).

The two simulation scripts are in [`sim/`](sim) and need `ngspice`:
`python3 switch.py` (radio power switch) and `python3 filters.py` (filters and audio paths).

## 1. What the radio draws

| State | Current | Source |
|---|---|---|
| Standby | up to 75 mA | UV-5R manual |
| Receiving | 380 mA | UV-5R manual |
| Transmitting, high power | up to 1.4 A | UV-5R manual |
| Transmitting, high power | 2.0 A | Measured by one reviewer of the battery eliminator |

The manual's figures are at the battery voltage of 7.4 V. The battery eliminator turns 12 V into 7.4 V. The same reviewer
found a linear regulator (LM317, a 1.5 A part) inside, and a linear regulator draws the same current at its input as it
delivers. The design therefore
assumes **2 A at 12 V** as the worst case, and the eliminator itself then turns about 9 W into heat while transmitting.
That is more than such an eliminator can handle for long: transmit on low power, or use an eliminator with a switching
converter (Baofeng's own is specified for 3 A).

Supply current of the whole station at 12 V: about 0.13 A idle, 0.45 A receiving, 1.5 to 2.1 A transmitting.
A 3 A fuse in the supply lead covers this with margin.

## 2. 12 V input

| Item | Value |
|---|---|
| Working range | 10 to 15 V |
| Reverse polarity | Blocked by D5 (SS34, 40 V, 3 A) |
| Surges | D6 (SMBJ15A): conducts from about 16.7 V, clamps to 24.4 V at its rated pulse current. The 3.3 V converter is rated to 32 V, the power switch to 30 V |
| Voltage drop to the radio output at 1.4 A | about 0.75 V: diode 0.42 V, two ferrite beads about 0.14 V, switch 0.03 V, tracks and terminals the rest |
| Heat in D5 | 0.42 V × 1.4 A ≈ 0.6 W while transmitting (0.9 W at 2 A) |

With a 12.0 V supply the eliminator sees about 11.2 V while transmitting. A 13.8 V supply gives more room.

## 3. Radio power switch (simulated)

Q2 (AO4407A, P-channel) switches the 12 V to the eliminator. R24 and R25 (10 kΩ each) set the gate voltage, C42 (100 nF
gate to drain) slows the switch down, C43 (10 µF gate to source) holds the switch off when the supply is plugged in.
The simulation uses 7 µF for C43 to allow for tolerance and voltage dependence, and a 470 µF capacitor in the eliminator.

| Case | Result |
|---|---|
| Plugging in the supply with the switch off | Gate reaches −0.21 V, far below the −1.7 to −3 V at which the FET starts to conduct. Output stays at 0.02 V |
| Same with a 24 V surge and C43 at only 5 µF | −0.58 V: still off |
| Same **without** C43 | Output jumps to 7.2 V for a moment: the radio would get a power pulse. This is why C43 is there |
| Switching on | Starts after 18 ms, output rises in 4.5 ms, peak current 1.5 A |
| Switching on into 1000 µF / 2200 µF | Peak 2.4 A / 3.8 A |
| Switching on at 13.8 V | Peak 1.9 A |
| Stress in Q2 while switching on | Peak 7 W, 32 mJ in total (17 W, 131 mJ into 2200 µF) |
| Switching off at 2 A | Peak 3.8 W, 58 mJ, output falls in 16 ms |
| Gate voltage when on | −5.7 V at 12 V, −6.6 V at 13.8 V (limit ±25 V) |
| Loss when on | 2 A² × about 20 mΩ ≈ 0.08 W |

Still to do: compare the switch-on pulse with the safe-operating-area graph in the AO4407A datasheet. The values are small
for an SO-8 power FET, but the graph was not consulted.

## 4. 3.3 V supply

U4 (AP63203, fixed 3.3 V, 2 A, 1.1 MHz) with L1 (4.7 µH, saturation 3.8 A) and 2 × 22 µF at the output.

| Item | Calculation | Result |
|---|---|---|
| Load | ESP32-S3 with Wi-Fi active about 0.13 A, peaks to 0.35 A while sending; codec 8 mA; lights a few mA | 0.17 A average, 0.4 A peak |
| Input current at 12 V | 3.3 V × 0.17 A ÷ (0.85 × 12 V) | 55 mA average, 130 mA peak |
| Inductor ripple current | 3.3 × (1 − 3.3/12) ÷ (4.7 µH × 1.1 MHz) | 0.46 A peak to peak |
| Peak inductor current | 0.4 + 0.46/2 | 0.63 A, against 3.8 A saturation |
| Output ripple | 0.46 ÷ (8 × 1.1 MHz × about 25 µF effective) | about 2 mV |
| Drop along the 3.3 V track | 0.35 A | about 21 mV |
| Input bead FB3 | rated 200 mA, carries 130 mA peak | within rating |

The converter also runs from the USB socket (5 V through D8, converter works from 3.8 V), so the board can be flashed and
set up without the 12 V supply. D7 and D8 keep the two supplies apart. The radio output is fed from 12 V only.

The supply voltage is measured through R34/R35 (100 kΩ / 10 kΩ, factor 11): 13.8 V gives 1.25 V at the pin, and the
measuring range ends near 19 V. Below 1 V the page shows "USB power".

## 5. Filters on the radio lines (simulated)

Every wire of the K1 cable passes a filter at the header: 100 pF to ground, a ferrite bead (600 Ω at 100 MHz), and 1 nF to
ground (100 pF on the PTT and serial lines, which carry data). The transmitter's own signal travels back along the cable
as a common-mode current; the filters keep it out of the codec and the processor.

| Line | 145 MHz | 435 MHz |
|---|---|---|
| Speaker | −84 dB | −90 dB |
| Microphone | −83 dB | −89 dB |
| PTT, serial | −59 dB | −86 dB |
| Bead and one capacitor only, for comparison | −37 dB | −50 dB |
| 12 V output to the radio (bead, 1 nF, 100 nF) | −81 dB | −79 dB |

The model includes the capacitors' own inductance and the bead's parallel capacitance, but not the board: ground
impedance and coupling around the filter limit a real two-layer board to roughly 40 to 60 dB. That is still the difference
between a transmitter that resets the processor and one that does not, but only a test with the radio transmitting next to
the board will show the margin.

In the audio band the filters do nothing: the response of both audio paths is flat within 0.1 dB from 300 Hz to 10 kHz.

## 6. Audio levels

**Receive.** Radio speaker output → R40/R41 (10 kΩ / 1.5 kΩ) → C69 → codec input (6 kΩ).

| Item | Value |
|---|---|
| Division, with the codec's input resistance | 0.107 (−19.4 dB) |
| Speaker output at full volume (1 W into 8 Ω) | 2.8 V RMS → 0.30 V RMS at the codec |
| Codec full scale at 0 dB gain | 1 V RMS at the pin |
| Speaker voltage that reaches full scale | 9.3 V at 0 dB gain, 2.3 V at 12 dB, **1.2 V at 18 dB (default)**, 0.3 V at 30 dB |
| Lower corner frequency | 22 Hz |

So with the default gain the radio's volume control can be anywhere up to about 40 % of full voltage before the input
overloads, and at the highest gain a quiet setting of the volume control is enough. The gain is set in the codec's analog
input amplifier, so a low volume setting does not cost resolution.

**Transmit.** Codec output → C64 → R42/R43 (10 kΩ / 1.5 kΩ) → C13 → radio microphone input.

| Item | Value |
|---|---|
| Division into an assumed 2.2 kΩ microphone input | 0.081 (−21.8 dB) |
| Codec output at full scale | 1 V RMS between its two output pins; this board uses one pin, so 0.5 to 1 V RMS (to be measured) |
| At the radio at full scale, 0 dB | 40 to 80 mV RMS |
| At the radio with the default −12 dB | 10 to 20 mV RMS at full scale; normal speech sits 10 to 20 dB below that |

A handheld's microphone input expects a few millivolts, so the default is a plausible starting point and the setting covers
40 dB. The right value has to be found on the air.

## 7. Control lines

| Line | Calculation |
|---|---|
| PTT | Pin → R11 (1.5 kΩ) → Q1B: base current (3.3 − 0.7) ÷ 1.5 kΩ = 1.7 mA, enough to hold the radio's PTT line (a few mA) low through R13 (22 Ω). R27 (100 kΩ) keeps the transistor off while the processor pin floats during a reset |
| Radio power | Pin → R10 (1.5 kΩ) → Q1A → R12 (22 Ω) → R25. R26 (100 kΩ) keeps it off during a reset |
| Serial to radio | R8 (100 Ω) with 200 pF of filter capacitance: 20 ns, against a bit time of 104 µs at 9600 baud. Not used by the firmware yet |
| I2S clocks | Master clock 4.096 MHz, bit clock 512 kHz, 22 Ω in series at the source |

## 8. Not covered by calculation

- Temperatures. D5 at 0.6 to 0.9 W during transmissions is the warmest part; with the two-minute limit and normal duty
  cycle this is fine on paper, but it was not modelled.
- Wi-Fi range and the effect of the board and a housing on the antenna.
- Immunity to the radio's own field (section 5 covers the cable, not the field).
- Noise: hum and digital noise in the audio. The codec has its own filtered supply (FB12, C57, C58).
