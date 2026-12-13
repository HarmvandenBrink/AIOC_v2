"""Web gateway: radio audio to the browser, browser microphone to the radio, PTT and radio power.

Audio is 16 kHz mono signed 16-bit PCM in both directions, carried over one WebSocket.
Capture and playback use arecord/aplay subprocesses, so no audio library is needed.
"""
import argparse
import array
import asyncio
import hashlib
import hmac
import json
import logging
import math
import os
import re
import secrets
import shlex
import signal
import ssl
import time
import tomllib

from aiohttp import WSMsgType, web

from .hid import AiocGpio

log = logging.getLogger("aioc-remote")
HERE = os.path.dirname(os.path.abspath(__file__))
RATE = 16000
CHUNK = 640  # bytes = 20 ms

DEFAULTS = {
    "listen": "127.0.0.1",
    "port": 8073,
    "password": "",
    "tls_cert": "",
    "tls_key": "",
    "alsa_device": "",          # empty = find the AIOC sound card
    "capture_cmd": "",          # empty = arecord on alsa_device
    "playback_cmd": "",         # empty = aplay on alsa_device
    "hid_device": "",           # empty = autodetect
    "tx_enabled": True,
    "tx_timeout": 120,          # seconds, hard limit per transmission
    "tx_idle_timeout": 2.0,     # seconds without audio from the browser before PTT is dropped
    "tx_delay": 0.15,           # seconds between PTT and first audio
    "power_control": False,     # True when a switch for the radio supply hangs on OUT2 (not part of the AIOC)
    "power_on_start": True,
    "squelch_level": 0.01,      # RX level (0..1) shown as 'receiving'
}


def load_config(path):
    cfg = dict(DEFAULTS)
    if path:
        with open(path, "rb") as fh:
            cfg.update(tomllib.load(fh))
    unknown = set(cfg) - set(DEFAULTS)
    if unknown:
        raise SystemExit("unknown config keys: %s" % ", ".join(sorted(unknown)))
    return cfg


def find_alsa_device():
    try:
        with open("/proc/asound/cards") as fh:
            for line in fh:
                m = re.match(r"\s*(\d+)\s+\[(\S+)\s*\]", line)
                if m and re.search(r"AIOC|All-In-One|USB Audio Device|CM108", line, re.I):
                    return "plughw:CARD=%s,DEV=0" % m.group(2)
    except OSError:
        pass
    return "default"


def level_of(pcm):
    a = array.array("h"); a.frombytes(pcm[: len(pcm) // 2 * 2])
    if not a:
        return 0.0
    return math.sqrt(sum(s * s for s in a[::4]) / len(a[::4])) / 32768.0


class Gateway:
    def __init__(self, cfg):
        self.cfg = cfg
        self.gpio = AiocGpio(cfg["hid_device"] or None)
        self.clients = set()
        self.talker = None          # websocket that holds the PTT
        self.tx_proc = None
        self.tx_started = 0.0
        self.tx_last_audio = 0.0
        self.rx_level = 0.0
        self.error = ""
        self.secret = secrets.token_bytes(32)
        dev = cfg["alsa_device"] or find_alsa_device()
        self.capture_cmd = cfg["capture_cmd"] or "arecord -q -D %s -f S16_LE -r %d -c 1 -t raw --buffer-time=100000" % (dev, RATE)
        self.playback_cmd = cfg["playback_cmd"] or "aplay -q -D %s -f S16_LE -r %d -c 1 -t raw" % (dev, RATE)
        self._tx_lock = asyncio.Lock()

    # ---- hardware ---------------------------------------------------------------
    def _gpio(self, fn, on):
        try:
            fn(on); self.error = ""
            return True
        except OSError as e:
            self.error = "AIOC: %s" % e
            log.error(self.error)
            return False

    def status(self):
        return {"type": "status", "ptt": self.talker is not None, "power": self.gpio.power_on, "power_control": self.cfg["power_control"],
                "tx_enabled": self.cfg["tx_enabled"], "tx_timeout": self.cfg["tx_timeout"], "rx_level": round(self.rx_level, 4),
                "receiving": self.rx_level >= self.cfg["squelch_level"] and self.talker is None, "clients": len(self.clients), "error": self.error}

    async def broadcast_status(self):
        msg = json.dumps(self.status())
        for ws in list(self.clients):
            try:
                await ws.send_str(msg)
            except Exception:
                self.clients.discard(ws)

    # ---- receive path -----------------------------------------------------------
    async def rx_task(self):
        while True:
            try:
                proc = await asyncio.create_subprocess_exec(*shlex.split(self.capture_cmd), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
                log.info("capture started: %s", self.capture_cmd)
                last = 0.0
                while True:
                    data = await proc.stdout.readexactly(CHUNK)
                    self.rx_level = 0.7 * self.rx_level + 0.3 * level_of(data)
                    if self.talker is None:      # half duplex: no receive audio while we transmit
                        for ws in list(self.clients):
                            try:
                                await asyncio.wait_for(ws.send_bytes(data), 0.25)
                            except Exception:           # closed or too slow: drop this listener
                                self.clients.discard(ws)
                    now = time.monotonic()
                    if now - last > 0.5:
                        last = now; await self.broadcast_status()
            except asyncio.IncompleteReadError:
                self.error = "audio capture stopped"
            except (OSError, ValueError) as e:
                self.error = "audio capture: %s" % e
            except asyncio.CancelledError:
                raise
            log.warning("%s, retry in 3 s", self.error)
            await self.broadcast_status()
            await asyncio.sleep(3)

    # ---- transmit path ----------------------------------------------------------
    async def ptt_on(self, ws):
        async with self._tx_lock:
            if not self.cfg["tx_enabled"] or self.talker is not None:
                return False
            if self.cfg["power_control"] and not self.gpio.power_on:
                return False
            if not self._gpio(self.gpio.ptt, True):
                self._gpio(self.gpio.ptt, False)
                return False
            self.talker = ws
            self.tx_started = self.tx_last_audio = time.monotonic()
            try:
                self.tx_proc = await asyncio.create_subprocess_exec(*shlex.split(self.playback_cmd), stdin=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.DEVNULL)
            except OSError as e:
                self.error = "audio playback: %s" % e
                await self._release()
                return False
            log.info("PTT on")
        await self.broadcast_status()
        return True

    async def _release(self):
        proc, self.tx_proc = self.tx_proc, None
        if proc is not None:
            try:
                proc.stdin.close()
                await asyncio.wait_for(proc.wait(), 1.5)   # let the last audio play out
            except (asyncio.TimeoutError, OSError):
                proc.kill()
        self._gpio(self.gpio.ptt, False)
        if self.gpio.ptt_on:            # the write failed: try again, never stay keyed silently
            await asyncio.sleep(0.2); self._gpio(self.gpio.ptt, False)
        self.talker = None
        log.info("PTT off")

    async def ptt_off(self, ws=None, reason=""):
        async with self._tx_lock:
            if self.talker is None or (ws is not None and ws is not self.talker):
                return
            talker = self.talker
            await self._release()
        if reason and not talker.closed:
            try:
                await talker.send_str(json.dumps({"type": "tx_stopped", "reason": reason}))
            except Exception:
                pass
        await self.broadcast_status()

    async def tx_audio(self, ws, data):
        if ws is not self.talker or self.tx_proc is None:
            return
        now = time.monotonic()
        self.tx_last_audio = now
        if now - self.tx_started < self.cfg["tx_delay"]:
            return
        try:
            self.tx_proc.stdin.write(data)
            await self.tx_proc.stdin.drain()
        except (OSError, ConnectionError):
            await self.ptt_off(reason="audio playback failed")

    async def watchdog(self):
        """Independent of the browser: enforces the transmit time limit and drops a silent PTT."""
        while True:
            await asyncio.sleep(0.2)
            if self.talker is None:
                continue
            now = time.monotonic()
            if now - self.tx_started > self.cfg["tx_timeout"]:
                await self.ptt_off(reason="transmit time limit reached")
            elif now - self.tx_last_audio > self.cfg["tx_idle_timeout"] or self.talker.closed:
                await self.ptt_off(reason="no audio from browser")

    async def set_power(self, on):
        if not self.cfg["power_control"]:
            return
        if not on:
            await self.ptt_off(reason="radio switched off")
        self._gpio(self.gpio.power, on)
        log.info("radio power %s", "on" if on else "off")
        await self.broadcast_status()

    # ---- web --------------------------------------------------------------------
    def _token(self):
        return hmac.new(self.secret, b"session", hashlib.sha256).hexdigest()

    def authed(self, request):
        if not self.cfg["password"]:
            return True
        return hmac.compare_digest(request.cookies.get("aioc_session", ""), self._token())

    async def h_index(self, request):
        name = "index.html" if self.authed(request) else "login.html"
        return web.FileResponse(os.path.join(HERE, "static", name), headers={"Cache-Control": "no-store"})

    async def h_login(self, request):
        form = await request.post()
        await asyncio.sleep(0.5)    # slows down guessing
        if not hmac.compare_digest(str(form.get("password", "")).encode(), self.cfg["password"].encode()):
            raise web.HTTPSeeOther("/?failed=1")
        resp = web.HTTPSeeOther("/")
        resp.set_cookie("aioc_session", self._token(), httponly=True, samesite="Strict", secure=request.secure, max_age=30 * 86400)
        return resp

    async def h_ws(self, request):
        if not self.authed(request):
            raise web.HTTPForbidden()
        origin = request.headers.get("Origin")
        if origin and origin.split("://", 1)[-1] != request.host:
            raise web.HTTPForbidden()   # no cross-site use of the session cookie
        ws = web.WebSocketResponse(heartbeat=10, max_msg_size=65536)
        await ws.prepare(request)
        self.clients.add(ws)
        await ws.send_str(json.dumps(self.status()))
        try:
            async for msg in ws:
                if msg.type == WSMsgType.BINARY:
                    await self.tx_audio(ws, msg.data)
                elif msg.type == WSMsgType.TEXT:
                    try:
                        m = json.loads(msg.data)
                    except ValueError:
                        continue
                    if m.get("type") == "ptt":
                        if m.get("on"):
                            ok = await self.ptt_on(ws)
                            await ws.send_str(json.dumps({"type": "ptt_ack", "ok": ok}))
                        else:
                            await self.ptt_off(ws)
                    elif m.get("type") == "power":
                        await self.set_power(bool(m.get("on")))
        finally:
            self.clients.discard(ws)
            await self.ptt_off(ws)
        return ws

    async def on_startup(self, app):
        self._gpio(self.gpio.ptt, False)
        if self.cfg["power_control"]:
            self._gpio(self.gpio.power, bool(self.cfg["power_on_start"]))
        app["tasks"] = [asyncio.create_task(self.rx_task()), asyncio.create_task(self.watchdog())]

    async def on_cleanup(self, app):
        for t in app["tasks"]:
            t.cancel()
        async with self._tx_lock:
            if self.talker is not None:
                await self._release()
        self._gpio(self.gpio.ptt, False)

    def app(self):
        app = web.Application()
        app.add_routes([web.get("/", self.h_index), web.post("/login", self.h_login), web.get("/ws", self.h_ws)])
        app.on_startup.append(self.on_startup)
        app.on_cleanup.append(self.on_cleanup)
        return app


def main(argv=None):
    p = argparse.ArgumentParser(prog="aioc-remote")
    p.add_argument("-c", "--config", default=os.environ.get("AIOC_REMOTE_CONFIG", ""))
    p.add_argument("-v", "--verbose", action="store_true")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verbose else logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    cfg = load_config(a.config)
    if not cfg["password"] and cfg["listen"] not in ("127.0.0.1", "::1", "localhost"):
        raise SystemExit("refusing to listen on %s without a password" % cfg["listen"])
    sslctx = None
    if cfg["tls_cert"]:
        sslctx = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
        sslctx.load_cert_chain(cfg["tls_cert"], cfg["tls_key"] or None)
    gw = Gateway(cfg)
    web.run_app(gw.app(), host=cfg["listen"], port=cfg["port"], ssl_context=sslctx, print=None, handle_signals=True)


if __name__ == "__main__":
    main()
