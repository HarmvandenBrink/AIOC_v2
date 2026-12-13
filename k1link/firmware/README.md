# K1 Link firmware

Firmware for the Innoshift K1 Link board (ESP32-S3-WROOM-1-N16R8 with an ES8311 audio codec). It joins your Wi-Fi network
and serves a web page over HTTPS for listening to and talking through the radio.

> Not run on hardware yet. It compiles without warnings with ESP-IDF 5.5.6 (binary 1.0 MB), and its web part and pages
> pass the tests in [`host_test`](host_test) on a PC. Audio, codec settings, HTTPS and Wi-Fi on the chip are untested.
> Other ESP-IDF versions were not tried.

## Build and flash

You need [ESP-IDF](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/get-started/) 5.5 (5.1 to 5.4 should
work but were not tried; not 6.x: the codec driver uses the older I2C interface). The build downloads two Espressif
components from the component registry: the ES8311 driver and mDNS.

```sh
cd k1link/firmware
idf.py set-target esp32s3
idf.py build
idf.py -p /dev/ttyACM0 flash monitor      # USB-C socket of the board; on Windows a COM port
```

The board appears as a USB serial port. If flashing does not start, hold BOOT while plugging in the cable.
Later versions can be uploaded from the settings page (`build/k1link.bin`).

## How it works

| File | Task |
|---|---|
| `main/main.c` | Start-up, Wi-Fi, status light, BOOT button, main loop |
| `main/web.c` | HTTPS server, sign-in, settings, firmware upload, WebSocket for audio and control, transmit safeguards |
| `main/audio.c` | ES8311 over I2S (16 kHz mono): receive level, squelch gate, transmit buffer |
| `main/radio.c` | PTT, radio power switch, supply voltage measurement, lights |
| `main/settings.c` | Settings in flash (NVS), password hash, session token |
| `main/tls.c` | Makes the board's own key and certificate on first start |
| `main/www/` | The pages, embedded in the firmware |
| `main/k1link.h` | Pin assignment and shared declarations |

**Start-up.** The PTT and radio-power outputs are set low before anything else. Without stored Wi-Fi details or device
password the board starts in setup mode: an open access point `K1Link-Setup-xxxx` with a setup page on `http://192.168.4.1`.
Otherwise it joins the network, starts the codec and the HTTPS server on port 443, and announces itself as `k1link.local`.

**Sign-in.** The password is stored as PBKDF2-HMAC-SHA256 (10 000 rounds, random salt). A correct password gives a session
cookie (`HttpOnly`, `Secure`, `SameSite=Strict`) that the browser keeps for 30 days and that stops working when the
password changes. Five wrong passwords block
sign-in for a minute. Changes to settings are refused when the request comes from another web site.

**WebSocket** (`/ws`). The page first fetches a one-time ticket from `/api/ticket` with its session and sends it as the first
WebSocket message; a ticket is valid for 15 seconds and works once. A connection that has not presented a ticket receives
nothing, and anything else it sends closes it. After that:

| Direction | Message |
|---|---|
| both | Binary frames: audio, 16 kHz mono, signed 16 bit little-endian. The board sends 20 ms frames, the page 40 ms |
| page → board | `{"type":"ptt","on":true}` / `false`, `{"type":"power","on":true}` / `false`, `{"type":"ping"}` |
| board → page | `{"type":"status", ...}` twice a second: `ptt`, `power`, `receiving`, `rx_level`, `vin`, `rssi`, `tx_timeout`, `error` |
| board → page | `{"type":"ptt_ack","ok":true}` / `false`, `{"type":"tx_stopped","reason":"..."}` |

This is the protocol of the Raspberry Pi gateway in [`pi/`](../../pi), plus the ticket.

**Transmit safeguards.** Only one user transmits at a time. The transmitter is released when that user's connection ends,
when no audio has arrived for 2 seconds, after the time limit (setting, 10 to 600 s, default 120 s), and when the radio is
switched off. These limits run in the main loop, separately from the web server task. A watchdog restarts the chip if the
main loop stops, and the outputs are off after any restart.

**Audio.** Received audio goes to every signed-in user, except while the board itself transmits. Transmit audio waits
until 100 ms is queued, to ride out network jitter, and plays out for 250 ms after the button is released. The codec's
input amplifier is set by *Receive gain* (0 to 30 dB) and its output by *Transmit level* (0 to −40 dB): the driver's
default of 30 dB input gain is meant for a microphone capsule and would overload on the radio's speaker signal.

**Firmware update.** An upload is written to the second firmware slot and started. It is kept only when it gets as far
as a working network connection and web server; otherwise the next restart returns to the previous version.

## Settings

| Setting | Default | Remark |
|---|---|---|
| Longest transmission | 120 s | 10 to 600 s |
| Receive gain | 18 dB | Input clips at about 1.2 V RMS from the radio's speaker output at this setting |
| Transmit level | −12 dB | Adjust while listening on a second receiver |
| Only pass audio above this level | 0 | 0 sends everything; the radio's own squelch normally does this job |
| Radio is powered through this device | yes | "no" hides the power button and allows transmitting without it |
| Switch the radio on at start-up | no | |
| Host name | k1link | Changing network settings restarts the board |

## Tests

`host_test` builds `web.c` and `settings.c` unchanged for the PC (ESP-IDF's "linux" target) with a simulated radio and
codec. `test_web.py` drives it the way the browser does and checks sign-in, settings, the ticket, audio flow in both
directions and every transmit safeguard (48 checks). `test_page.py` opens the real pages in headless Chrome with a
simulated microphone and operates them (19 checks).

```sh
cd k1link/firmware/host_test
idf.py --preview set-target linux         # needs libbsd-dev on Debian/Ubuntu
idf.py build
pip install aiohttp playwright
python3 test_web.py build/k1link_host_test.elf
python3 test_page.py build/k1link_host_test.elf /usr/bin/google-chrome
```

The PC build serves plain HTTP on port 8080 and has no Wi-Fi, certificate or firmware upload; those parts, `audio.c` and
`radio.c` are only compiled, not run.

## Known limits

- Programming the radio through the cable is not implemented; the two serial pins stay inputs.
- The certificate is self-made and has no alternative names; browsers show a warning.
- The session has no expiry of its own. Changing the password ends all sessions.
- No audio compression.
