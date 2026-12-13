# Host test

Runs the firmware's web module on a PC, without hardware.

`web.c` and `settings.c` are built unchanged for ESP-IDF's "linux" target, together with `main/host_main.c`, which stands
in for the radio and the codec: it delivers 50 frames of "received audio" per second, counts the transmit audio it is
given, and prints a line for every PTT and power change. `test_web.py` starts this program and behaves like the browser
page: it signs in, changes settings, opens WebSockets and talks. It checks what arrives and what the simulated radio did.

```sh
idf.py --preview set-target linux         # needs libbsd-dev on Debian/Ubuntu
idf.py build
pip install aiohttp
python3 test_web.py build/k1link_host_test.elf
```

48 checks, about 45 seconds. Covered: redirects and refusals without sign-in, the session cookie, settings (including
refusal of requests from another site and of out-of-range values), the one-time WebSocket ticket (missing, made-up, used
twice, expired), audio in both directions, one talker at a time, and every way a transmission ends: release, lost
connection, 2 s without audio, the time limit, radio switched off. Also four users at once, a fifth being refused,
malformed and oversized messages, password change and the sign-in lock.

Not covered, because the PC build has none of it: Wi-Fi, HTTPS and the certificate, firmware upload, the codec (`audio.c`)
and the pins (`radio.c`). The PC build listens on plain HTTP, port 8080.
