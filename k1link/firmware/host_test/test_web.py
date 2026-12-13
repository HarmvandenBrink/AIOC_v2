#!/usr/bin/env python3
"""Functional test of the K1 Link firmware's web module, run against the host build (see README.md in this folder).

    python3 test_web.py build/k1link_host_test.elf

The host build contains the real web.c and settings.c with a simulated radio and codec.  This script signs in, changes
settings and drives the WebSocket the way the browser page does, and checks the transmit safeguards.
Needs: pip install aiohttp.  Takes about 25 seconds.  Copyright (c) 2026 Innoshift B.V., MIT License."""
import asyncio, json, re, sys, time
import aiohttp

BASE, ORIGIN = "http://127.0.0.1:8080", "http://127.0.0.1:8080"
PASSWORD = "correct horse 1"
events, results, log = [], [], []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS  " if ok else "FAIL  ") + name + (("   [" + str(detail) + "]") if detail and not ok else ""), flush=True)


async def read_events(proc):
    while True:
        line = await proc.stdout.readline()
        if not line:
            return
        line = line.decode(errors="replace").strip()
        log.append(line)
        if line.startswith("EVENT"):
            events.append((time.monotonic(), line))


def last_event(prefix):
    return next((e for _, e in reversed(events) if e.startswith("EVENT " + prefix)), None)


async def login(s, pw):
    async with s.post(BASE + "/login", data={"password": pw}, allow_redirects=False) as r:
        return r.status, r.headers.get("Location"), r.headers.get("Set-Cookie", "")


class Client:
    """One browser tab: a WebSocket plus what arrived on it."""

    def __init__(self, s, cookie=None, origin=ORIGIN):
        self.s, self.h = s, {}
        if cookie:
            self.h["Cookie"] = cookie
        if origin:
            self.h["Origin"] = origin
        self.status, self.acks, self.stopped, self.audio, self.bad_audio, self.closed = {}, [], [], 0, 0, False

    async def open(self, ticket=None, auth=True):
        if auth and ticket is None:
            async with self.s.get(BASE + "/api/ticket", headers=self.h) as r:
                ticket = json.loads(await r.text())["ticket"]
        self.ticket = ticket
        self.ws = await self.s.ws_connect(BASE + "/ws", headers=self.h)
        self.task = asyncio.create_task(self.reader())
        if auth:
            await self.send(type="auth", ticket=ticket)
        return self

    async def reader(self):
        async for m in self.ws:
            if m.type == aiohttp.WSMsgType.BINARY:
                self.audio += 1
                self.bad_audio += len(m.data) != 640
            elif m.type == aiohttp.WSMsgType.TEXT:
                j = json.loads(m.data)
                if j["type"] == "status":
                    self.status = j
                elif j["type"] == "ptt_ack":
                    self.acks.append(j["ok"])
                elif j["type"] == "tx_stopped":
                    self.stopped.append((time.monotonic(), j["reason"]))
        self.closed = True

    async def send(self, **msg):
        await self.ws.send_str(json.dumps(msg, separators=(",", ":")))

    async def wait(self, cond, timeout=3.0):
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            if cond():
                return True
            await asyncio.sleep(0.02)
        return cond()

    async def talk(self, seconds, chunk=1280):
        n, t0 = 0, time.monotonic()
        while time.monotonic() - t0 < seconds and not self.stopped and not self.closed:
            await self.ws.send_bytes(bytes(chunk))
            n += 1
            await asyncio.sleep(0.04)
        return n

    async def close(self):
        await self.ws.close()
        self.task.cancel()


async def dropped(s, cookie=None, ticket=None, first=None, auth=True):
    """True when the server sends nothing on this connection and closes it."""
    c = await Client(s, cookie).open(ticket=ticket, auth=auth)
    if first:
        await c.ws.send_str(first)
    await c.wait(lambda: c.closed, 2.0)
    ok = c.closed and not c.status and c.audio == 0 and not c.acks
    await c.close()
    return ok


async def main(binary):
    for attempt in range(8):                    # the port can still be busy for a moment after a previous run
        proc = await asyncio.create_subprocess_exec(binary, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
        asyncio.create_task(read_events(proc))
        for _ in range(100):
            if last_event("ready") or proc.returncode is not None:
                break
            await asyncio.sleep(0.05)
        if last_event("ready"):
            break
        if proc.returncode is None:
            proc.terminate()
        await proc.wait()
        await asyncio.sleep(1.0)
    else:
        print("the host build did not start")
        return 2
    try:
        async with aiohttp.ClientSession(cookie_jar=aiohttp.DummyCookieJar()) as s:
            # ---- pages and sign-in
            async with s.get(BASE + "/", allow_redirects=False) as r:
                check("page without sign-in redirects to /login", r.status == 303 and r.headers.get("Location") == "/login")
            async with s.get(BASE + "/settings", allow_redirects=False) as r:
                check("settings page without sign-in redirects to /login", r.status == 303)
            async with s.get(BASE + "/api/settings") as r:
                check("settings data without sign-in is refused", r.status == 403)
            st, loc, ck = await login(s, "wrong password")
            check("wrong password: no session cookie", st == 303 and loc == "/login?failed" and "k1link_session" not in ck)
            st, loc, ck = await login(s, PASSWORD)
            m = re.match(r"k1link_session=([0-9a-f]{64});", ck)
            check("right password: session cookie", st == 303 and loc == "/" and m, ck)
            check("cookie is HttpOnly, Secure, SameSite=Strict", all(a in ck for a in ("HttpOnly", "Secure", "SameSite=Strict")), ck)
            cookie = "k1link_session=" + m.group(1)
            async with s.get(BASE + "/", headers={"Cookie": cookie}) as r:
                check("page with sign-in", r.status == 200 and "Hold to talk" in await r.text())
            padded = "other=" + "x" * 1200 + "; " + cookie
            async with s.get(BASE + "/api/settings", headers={"Cookie": padded}) as r:
                j = json.loads(await r.text())
                check("settings data, also with a long cookie header; network name with a quote is valid JSON",
                      r.status == 200 and j["ssid"] == 'test "net"' and j["tx_timeout"] == 120 and j["rx_gain"] == 18 and j["tx_atten"] == 12, j)
            forged = "k1link_session=" + "0" * 64
            async with s.get(BASE + "/", headers={"Cookie": forged}, allow_redirects=False) as r:
                check("made-up session cookie is refused", r.status == 303)

            # ---- settings
            form = {"tx_timeout": "10", "rx_gain": "7", "tx_atten": "20", "squelch": "0", "power_control": "1", "power_at_boot": "0",
                    "hostname": "k1link", "ssid": 'test "net"', "wifi_pass": "", "password": ""}
            async with s.post(BASE + "/api/settings", data=form, headers={"Cookie": cookie, "Origin": "http://evil.example"}) as r:
                check("settings change from another site is refused", r.status == 403)
            async with s.post(BASE + "/api/settings", data=form) as r:
                check("settings change without sign-in is refused", r.status == 403)
            async with s.post(BASE + "/api/settings", data=form, headers={"Cookie": cookie, "Origin": ORIGIN}) as r:
                check("settings change", r.status == 200 and (await r.text()) == "Saved.")
            async with s.post(BASE + "/api/settings", data={"tx_timeout": "5", "rx_gain": "99", "tx_atten": "41"}, headers={"Cookie": cookie, "Origin": ORIGIN}) as r:
                await r.text()
            async with s.get(BASE + "/api/settings", headers={"Cookie": cookie}) as r:
                j = json.loads(await r.text())
                check("values stored, gain rounded to a 3 dB step, out-of-range values ignored", j["tx_timeout"] == 10 and j["rx_gain"] == 6 and j["tx_atten"] == 20, j)
            check("gain change reaches the codec", last_event("gains") == "EVENT gains rx_gain=6 tx_atten=20", last_event("gains"))

            # ---- WebSocket access
            async with s.get(BASE + "/api/ticket") as r:
                check("no WebSocket ticket without sign-in", r.status == 403)
            async with s.get(BASE + "/api/ticket", headers={"Cookie": forged}) as r:
                check("no WebSocket ticket with a made-up cookie", r.status == 403)
            check("WebSocket that starts with a command instead of a ticket is dropped", await dropped(s, cookie, auth=False, first='{"type":"ptt","on":true}') and not last_event("ptt="))
            check("WebSocket with a made-up ticket is dropped", await dropped(s, cookie, ticket="0" * 32))
            check("WebSocket with a too short ticket is dropped", await dropped(s, cookie, ticket="abc"))
            quiet = await Client(s, cookie).open(auth=False)
            await asyncio.sleep(1.0)
            check("WebSocket that has not presented a ticket receives nothing", not quiet.status and quiet.audio == 0 and not quiet.closed)
            await quiet.close()
            a = await Client(s, cookie).open()
            await asyncio.sleep(1.2)
            check("receive audio streams at about 50 frames of 640 bytes per second", 45 <= a.audio <= 70 and a.bad_audio == 0, (a.audio, a.bad_audio))
            stt = a.status
            check("status message", stt.get("ptt") is False and stt.get("power") is False and stt.get("power_control") is True and stt.get("tx_timeout") == 10
                  and abs(stt.get("vin", 0) - 13.8) < 0.05 and stt.get("error") is None and abs(stt.get("rx_level", 0) - 0.12) < 0.001, stt)

            # ---- transmitting
            await a.send(type="ptt", on=True)
            await a.wait(lambda: a.acks)
            check("no transmitting while the radio is switched off", a.acks == [False] and not last_event("ptt="), a.acks)
            await a.send(type="power", on=True)
            check("radio power on", await a.wait(lambda: a.status.get("power") is True) and last_event("power") == "EVENT power=1")
            a.acks.clear()
            await a.ws.send_str('{ "type" : "ptt", "on" : true }')          # white space must not matter
            await a.wait(lambda: a.acks)
            check("push-to-talk accepted", a.acks == [True] and await a.wait(lambda: a.status.get("ptt") is True) and last_event("ptt=") == "EVENT ptt=1")
            before = a.audio
            sent = await a.talk(1.0)
            check("no receive audio while transmitting", a.audio - before <= 3, a.audio - before)
            await a.send(type="ptt", on=False)
            check("release ends the transmission after the short tail", await a.wait(lambda: a.status.get("ptt") is False, 1.0))
            check("all transmit audio reached the codec", last_event("ptt=0") == "EVENT ptt=0 tx_samples=%d" % (sent * 640), (last_event("ptt=0"), sent))

            check("a ticket works only once", await dropped(s, cookie, ticket=a.ticket))
            async with s.get(BASE + "/api/ticket", headers={"Cookie": cookie}) as r:
                old_ticket, old_ticket_time = json.loads(await r.text())["ticket"], time.monotonic()
            b = await Client(s, cookie).open()
            await b.wait(lambda: b.status)
            a.acks.clear()
            await a.send(type="ptt", on=True)
            await a.wait(lambda: a.acks)
            await b.send(type="ptt", on=True)
            await b.wait(lambda: b.acks)
            check("a second user cannot take over a transmission", a.acks == [True] and b.acks == [False], (a.acks, b.acks))
            task = asyncio.create_task(a.talk(0.8))
            for _ in range(10):
                await b.ws.send_bytes(bytes(1280))                              # audio from the wrong user
            await b.send(type="ptt", on=False)                                 # and a release from the wrong user
            sent = await task
            check("the transmission continues, the other user's release is ignored", b.status.get("ptt") is True and not a.stopped)
            a.ws._response.connection.transport.abort()                         # the browser vanishes without saying goodbye
            t0 = time.monotonic()
            ok = await b.wait(lambda: b.status.get("ptt") is False, 3.0)
            check("lost connection stops the transmitter (%.1f s)" % (time.monotonic() - t0), ok)
            check("audio from the other user was not transmitted", last_event("ptt=0") == "EVENT ptt=0 tx_samples=%d" % (sent * 640), (last_event("ptt=0"), sent))

            # ---- safeguards
            b.acks.clear()
            await b.send(type="ptt", on=True)
            await b.wait(lambda: b.acks)
            t0 = time.monotonic()
            await b.wait(lambda: b.stopped, 4.0)
            dt = time.monotonic() - t0
            check("transmitter drops after 2 s without audio (%.1f s)" % dt, b.stopped and b.stopped[-1][1] == "no audio received" and 1.7 < dt < 2.8 and last_event("ptt=").startswith("EVENT ptt=0"), b.stopped)
            b.stopped.clear(); b.acks.clear()
            await b.send(type="ptt", on=True)
            await b.wait(lambda: b.acks)
            t0 = time.monotonic()
            await b.talk(13.0)
            dt = time.monotonic() - t0
            check("time limit ends a long transmission (%.1f s, limit 10 s)" % dt, b.stopped and b.stopped[-1][1] == "time limit reached" and 9.7 < dt < 10.8 and b.acks == [True], (b.stopped, b.acks))
            await b.wait(lambda: b.status.get("ptt") is False)
            b.stopped.clear(); b.acks.clear()
            await b.send(type="ptt", on=True)
            await b.wait(lambda: b.acks)
            await b.send(type="power", on=False)
            await b.wait(lambda: b.stopped)
            check("switching the radio off ends the transmission", b.stopped and b.stopped[-1][1] == "radio switched off" and await b.wait(lambda: b.status.get("power") is False and b.status.get("ptt") is False), b.stopped)

            await asyncio.sleep(max(0, 15.5 - (time.monotonic() - old_ticket_time)))
            check("a ticket expires after 15 s", await dropped(s, cookie, ticket=old_ticket))

            # ---- robustness
            await b.ws.send_str("this is not json")
            await b.ws.send_str('{"type":"something else"}')
            await b.ws.send_bytes(bytes(3))
            await asyncio.sleep(0.3)
            check("unknown messages are ignored", not b.closed and last_event("ptt=").startswith("EVENT ptt=0"))
            others = [await Client(s, cookie).open() for _ in range(3)]
            await asyncio.sleep(0.3)
            before = [c.audio for c in others + [b]]
            await asyncio.sleep(1.0)
            rates = [c.audio - n for c, n in zip(others + [b], before)]
            check("four users at once, each with the full audio stream", all(c.status for c in others + [b]) and all(42 <= r <= 58 for r in rates), rates)
            check("a fifth user is dropped", await dropped(s, cookie))
            for c in others:
                await c.close()
            big = await Client(s, cookie).open()
            await big.ws.send_bytes(bytes(20000))
            check("oversized message closes that connection only", await big.wait(lambda: big.closed, 3.0) and not b.closed)
            await big.close()

            # ---- password change and sign-in lock
            async with s.post(BASE + "/api/settings", data={"password": "short"}, headers={"Cookie": cookie, "Origin": ORIGIN}) as r:
                check("a too short new password is not accepted", "not changed" in await r.text())
            async with s.post(BASE + "/api/settings", data={"password": "a new long password"}, headers={"Cookie": cookie, "Origin": ORIGIN}) as r:
                check("password change", "sign in again" in await r.text())
            async with s.get(BASE + "/", headers={"Cookie": cookie}, allow_redirects=False) as r:
                check("old session ends with the password change", r.status == 303)
            async with s.get(BASE + "/api/ticket", headers={"Cookie": cookie}) as r:
                check("no WebSocket ticket with the old session", r.status == 403)
            st, loc, ck = await login(s, PASSWORD)
            check("old password no longer works", "k1link_session" not in ck)
            st, loc, ck = await login(s, "a new long password")
            check("new password works", st == 303 and loc == "/" and "k1link_session=" in ck)
            for _ in range(5):
                await login(s, "guess")
            st, loc, ck = await login(s, "a new long password")
            check("sign-in is blocked after five wrong passwords", loc == "/login?failed" and "k1link_session" not in ck)
            await b.close()
    finally:
        if proc.returncode is not None:             # the program under test must still be running here
            print("the host build stopped by itself (exit code %s); its last output:" % proc.returncode)
            print("\n".join("    " + l for l in log[-25:]))
            results.append(("host build kept running", False))
        else:
            proc.terminate()
        await proc.wait()
    failed = [n for n, ok in results if not ok]
    print("\n%d checks, %d failed" % (len(results), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "build/k1link_host_test.elf")))
