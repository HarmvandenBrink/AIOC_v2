# Innoshift K1 Link

A stand-alone box that puts a Baofeng UV-5R (or another handheld with the two-pin "K1" Kenwood connector) on your network.
You open a web page on a laptop or phone, listen to the radio and talk through it with a push-to-talk button.
No Raspberry Pi and no PC: an ESP32-S3 on the board does everything over Wi-Fi.

![Board, top side](doc/img/board-assembly.png)

> **Status: revision 1, not built yet.** The board passes the KiCad design-rule check and matches its schematic, the firmware
> compiles, and the firmware's web part and pages pass functional tests on a PC. Nothing has been tested on real hardware: not the
> audio levels, not the codec, not HTTPS on the chip, not the behaviour next to a 5 W transmitter. Treat the first boards as
> prototypes. See [What has and has not been verified](#what-has-and-has-not-been-verified).

This is an original design by Innoshift. It lives in a fork of the [AIOC by Simon Küppers](https://github.com/skuep/AIOC),
which inspired it; see [NOTICE.md](../NOTICE.md) for origin and licences.

## What it does

| | |
|---|---|
| Listen and talk | Web page over HTTPS: live receive audio, hold-to-talk button (mouse, touch or space bar), level meter |
| Audio | ES8311 codec, 16 kHz mono, 16 bit; receive gain and transmit level adjustable in the settings page |
| Radio on/off | Switches the 12 V feed of the radio's battery eliminator, with a soft start |
| Safeguards | Transmitter drops when the browser disconnects, when no audio arrives for 2 s, and after a time limit (default 120 s). After a reset or crash the PTT and radio-power outputs are off |
| Access | Password, sign-in lock after five wrong attempts, up to four users at once (one can transmit at a time) |
| Supply | 10–15 V DC (12 V or 13.8 V station supply). Reverse-polarity and surge protection. About 55 mA at 12 V for the board itself (calculated) |
| Network | 2.4 GHz Wi-Fi; found as `https://k1link.local` |
| Updates | Firmware upload from the settings page, with automatic return to the previous version if the new one does not come up |
| Board | 74 × 53 mm, two layers, parts on one side, four M3 holes |

How it fits together:

```
 12 V supply ──► protection ──┬─► 3.3 V converter ──► ESP32-S3 (Wi-Fi) ◄──► ES8311 codec
 (fuse 3 A)                   │                         │  │                   │   ▲
                              └─► soft-start switch ◄───┘  │ PTT               ▼   │
                                        │                  ▼               to mic  from speaker
                              12 V to battery eliminator   └────── RF filters on every line ──► K1 cable ──► radio
```

Documents:

- [Schematic (PDF)](doc/innoshift-k1-link-schematic.pdf)
- [Design calculations](doc/design-calculations.md): voltages, currents, filters, simulations
- [Firmware](firmware/README.md): build, flash, how it works, tests
- Pictures: [tracks](doc/img/board-tracks.png), [top copper](doc/img/board-top-copper.png), [bottom](doc/img/board-bottom.png)

## What you need

1. The assembled board (see [Ordering the board](#ordering-the-board)).
2. A UV-5R **battery eliminator** (the dummy battery with a 12 V car plug). The radio is then powered and switched by the board.
   Cheap ones contain a small linear regulator and get very hot at high transmit power: transmit on low power, or choose one
   with a switching converter.
3. A cable with the K1 plugs (2.5 mm and 3.5 mm). The easiest source is the cable of a cheap Baofeng speaker-microphone or
   programming cable: cut it and solder the wires to the six-pin header J4.
4. A 12 V or 13.8 V DC supply that can deliver 3 A, and a **3 A fuse** in the positive lead. The board has no fuse of its own.
5. For flashing: a USB-C cable and a computer with ESP-IDF.

## Connections

**J3, screw terminal** (each terminal is labelled on the board; seen from the front, pin 1 is the rightmost one)

| Pin | Label | Connect to |
|---|---|---|
| 1 | +12V | Supply positive, through the 3 A fuse |
| 2 | GND | Supply negative |
| 3 | GND | Battery eliminator negative |
| 4 | RADIO | Battery eliminator positive (12 V, switched by the board) |

**J4, six-pin header to the radio** (labelled on the board)

| Pin | Signal | K1 plug contact | Remark |
|---|---|---|---|
| 1 | GND | 2.5 mm sleeve | |
| 2 | AUX | not connected | Spare input (active low), for example a carrier-detect signal. Shown in the status message only |
| 3 | PTT | 3.5 mm sleeve | Pulled to ground to transmit. Also the radio's serial data input |
| 4 | TXD | 2.5 mm ring | Serial data from the radio. Not used by the firmware yet |
| 5 | SPK | 2.5 mm tip | Audio from the radio |
| 6 | MIC | 3.5 mm ring | Audio to the radio |

The 3.5 mm tip (supply for a speaker-microphone) stays unconnected. Check your cable with a multimeter before soldering:
wire colours differ between cables.

**J1, USB-C**: flashing, log output, and power for the logic while you work on it. It does not power the radio.

**Button BOOT**: hold while plugging in USB to force flashing mode. Hold for 5 seconds while running to erase all settings.

**Lights**

| Light | Meaning |
|---|---|
| Power (green) | 3.3 V present |
| Status, slow blink | Setup mode: waiting for you on its own Wi-Fi network |
| Status, fast blink | No Wi-Fi connection |
| Status, short flash every 2 s | Ready |
| Status, on | A browser is connected |
| TX (red) | Transmitting |

## Ordering the board

Files for JLCPCB are in [`hardware/production`](hardware/production):

| File | Use |
|---|---|
| `GERBER-innoshift-k1-link.zip` | Board: 2 layers, 1.6 mm, 1 oz copper, any colour |
| `BOM-innoshift-k1-link.csv` | Parts for assembly (31 lines) |
| `CPL-innoshift-k1-link.csv` | Placement (92 parts, top side) |
| `parts-innoshift-k1-link.csv` | Complete parts list with remarks |

Before you confirm the order:

1. **Check every part's rotation in JLCPCB's placement preview.** The placement file has no JLCPCB rotation corrections yet.
   Look in particular at the ESP32 module (U1), the codec (U5), the converter (U4), the diodes, the two transistors and the USB socket.
2. **Three part numbers were filled in from memory and not looked up:** C1588 (1 nF), C25804 (10 kΩ), C25803 (100 kΩ). Check
   that JLCPCB shows the right part for each. All other numbers were looked up, but stock changes: replace what is unavailable
   with a part of the same value, size and voltage rating.
3. The terminal block J3 and the header J4 are through-hole parts and not in the assembly files: solder them yourself.
4. The Innoshift name is printed as plain text. The logo itself still has to be added to the silkscreen.

The board is generated by scripts (`hardware/scripts`, single source of truth `design.py`); `sh scripts/build.sh` in
`hardware/` rebuilds board, schematic, checks and production files with KiCad 7.

## First use

1. Flash the firmware ([firmware/README.md](firmware/README.md)).
2. Connect radio and supply. Set the radio to the channel you want, volume at about one third, VOX off, and set the radio's
   own time-out timer (menu TOT) as a second line of defence.
3. Power up. The status light blinks slowly and the board opens the Wi-Fi network `K1Link-Setup-xxxx`. Join it and open
   `http://192.168.4.1`. Enter your Wi-Fi name and password and choose a password (at least 10 characters) for the device.
4. The board restarts and joins your network. Open `https://k1link.local` (or the address your router shows). The browser
   warns about the certificate, because the board made its own: accept it once.
5. Sign in, press **Start audio**, allow the microphone, switch the radio on with the **Radio power** button, and hold the
   large button to talk.
6. Open **Settings** and adjust *Receive gain* until normal speech moves the level meter to about two thirds, then adjust
   *Transmit level* while listening on a second receiver.

If the Wi-Fi details were wrong, the status light keeps blinking fast: hold BOOT for 5 seconds and start again.

## Security

- Use it inside your own network, or reach it through a VPN. Do not forward a port from the internet to it.
- The page needs HTTPS, because browsers only allow the microphone on secure pages. The board's own certificate gives a
  warning; a reverse proxy with a real certificate in front of it removes the warning (it must pass the `Host` header on
  unchanged). On iPhone and iPad a self-made certificate may not be enough for the audio connection; this has not been tried.
- First-time setup runs over an open Wi-Fi network without encryption. Do it once, close to the board.
- The Wi-Fi password is stored in the chip's flash without encryption, as is usual on these modules. The device password is
  stored as a salted hash.
- You are responsible for operating within your licence, including for transmissions made remotely.

## What has and has not been verified

| Checked | Result |
|---|---|
| Board against KiCad design rules | No unconnected nets, no clearance or short-circuit errors. Remaining reports are inside the USB socket's library footprint and cosmetic silkscreen and courtyard warnings (`hardware/drc-report.txt`) |
| Board against schematic | 98 parts, 285 pads: identical |
| Radio power switch, RF filters | Simulated (ngspice), see the design calculations |
| Supply, audio levels, currents | Calculated by hand, see the design calculations |
| Firmware | Compiles without warnings with ESP-IDF 5.5.6 for the ESP32-S3 (binary about 1.0 MB) |
| Firmware web part (sign-in, settings, WebSocket protocol, transmit safeguards) | 48 checks pass on a PC build with a simulated radio and codec (`firmware/host_test`) |
| The pages in a real browser | 19 checks pass in headless Chrome against that PC build: sign-in, audio with a simulated microphone, talk button, settings |

| Not checked | Why it matters |
|---|---|
| Anything on real hardware | Audio levels, codec settings, HTTPS and Wi-Fi on the chip, update over the air: all first-time on your bench |
| Behaviour next to the transmitter | The filters are designed and simulated with ideal parts. A handheld at 5 W a few centimetres from an unshielded board can still upset it. Keep the antenna away from the board, or use an external antenna on the radio |
| Wi-Fi antenna | The module's antenna sits at the board edge with a copper-free zone. Range in a metal box will be poor: use a plastic box, or the module version with an antenna connector (ESP32-S3-WROOM-1U, same footprint) |
| Heat | The input diode dissipates about 0.6 W while transmitting (calculated). Not measured |
| JLCPCB assembly | Rotations and three part numbers, see above |

Not built in: programming the radio through the cable (the serial lines are routed, the firmware leaves them alone), and
audio compression (plain 16 kHz PCM, about 260 kbit/s per listener).

## Licence

MIT, see [LICENSE](LICENSE). Third-party parts and the relation to the original AIOC: [NOTICE.md](../NOTICE.md).
