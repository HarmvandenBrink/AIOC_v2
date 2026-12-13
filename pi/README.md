# aioc-remote: Raspberry Pi software

Listen to the radio and talk through it from a web browser on a laptop or phone.

- Receive audio is streamed to every connected browser.
- A hold-to-talk button (or the space bar) keys the radio through the AIOC and sends the browser microphone to it.
- Optional radio power on/off, for when you add a switch for the radio's supply on the AIOC's second output (OUT2). The
  AIOC itself has no such switch; leave `power_control = false` otherwise.

**Status:** the server logic is covered by a self-test with simulated audio and a simulated HID device (`python3 tests/test_gateway.py`). It has not been run against a real AIOC, radio or phone browser yet.

## Install

On Raspberry Pi OS Bookworm or newer, with the AIOC plugged in:

```
cd pi
sudo ./install.sh
```

This installs the service `aioc-remote`, a udev rule, a generated password and a self-signed certificate in `/etc/aioc-remote/`, and the test tool `aiocctl`.
Open `https://<pi-address>:8073/`, accept the certificate once, sign in and press "Start audio".

Check the hardware first:

```
aiocctl find          # hidraw device of the AIOC
aiocctl power on      # only with your own radio supply switch on OUT2
aiocctl ptt 1         # key the transmitter for one second (use a dummy load or a free frequency)
arecord -l            # the AIOC must be listed as a sound card
```

Set the levels once with `alsamixer` (select the AIOC card) and the volume knob of the radio.

## Safety

- Transmissions are limited three ways: `tx_timeout` in the config, a watchdog that drops PTT when the browser stops sending audio or disconnects, and the time-out timer (TOT) of the radio itself, which you should set as well.
- Only one browser can transmit at a time.
- Use it over a VPN (WireGuard, Tailscale). Do not forward the port on your router. Anyone who can sign in can transmit, so the password is the access control to your transmitter.
- Transmit only within your licence and identify with your call sign. The software does not do this for you.

## Files

| File | Purpose |
| --- | --- |
| `aioc_remote/server.py` | web server, audio streaming, PTT, watchdog |
| `aioc_remote/hid.py` | CM108-style GPIO over hidraw (GPIO3 = PTT, GPIO4 = radio power) |
| `aioc_remote/cli.py` | `aiocctl` |
| `aioc_remote/static/` | web page |
| `config.example.toml` | all settings |
| `tests/test_gateway.py` | self-test without hardware |
