"""Self-test without hardware: fake audio commands and a plain file standing in for the hidraw device.
Run:  python3 tests/test_gateway.py"""
import asyncio, json, os, sys, tempfile
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from aiohttp import web, ClientSession, WSMsgType, CookieJar
from aioc_remote.server import Gateway, DEFAULTS
from aioc_remote.hid import GPIO3, GPIO4

async def main():
    tmp = tempfile.mkdtemp(); hid = os.path.join(tmp, "hid"); out = os.path.join(tmp, "tx.raw"); open(hid, "wb").close()
    cfg = dict(DEFAULTS, password="geheim", port=18073, hid_device=hid, tx_timeout=3, tx_idle_timeout=1.0, tx_delay=0.0, power_control=True,
               capture_cmd="%s -c \"import sys,time\nwhile True:\n sys.stdout.buffer.write(bytes(640)); sys.stdout.flush(); time.sleep(0.02)\"" % sys.executable,
               playback_cmd="sh -c 'cat > %s'" % out)
    gw = Gateway(cfg); runner = web.AppRunner(gw.app()); await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", cfg["port"]).start()
    def gpio():
        d = open(hid, "rb").read(); assert len(d) >= 5 and d[-5] == 0 and d[-2] == (GPIO3 | GPIO4), d[-5:]
        return d[-3]
    base = "http://127.0.0.1:%d" % cfg["port"]
    async with ClientSession(cookie_jar=CookieJar(unsafe=True)) as s:
        async with s.get(base + "/") as r: assert "Password" in await r.text()
        try:
            await s.ws_connect(base + "/ws"); raise AssertionError("unauthenticated websocket accepted")
        except Exception as e: assert "403" in str(e), e
        async with s.post(base + "/login", data={"password": "fout"}, allow_redirects=False) as r: assert "failed" in r.headers["Location"]
        async with s.post(base + "/login", data={"password": "geheim"}, allow_redirects=False) as r: assert r.headers["Location"] == "/"
        assert gpio() == GPIO4, "power on at start, PTT off"
        ws = await s.ws_connect(base + "/ws")
        async def nxt(kind, timeout=3):
            async def f():
                while True:
                    m = await ws.receive()
                    if m.type == WSMsgType.BINARY and kind == "audio": return m.data
                    if m.type == WSMsgType.TEXT and json.loads(m.data)["type"] == kind: return json.loads(m.data)
                    assert m.type in (WSMsgType.BINARY, WSMsgType.TEXT), m
            return await asyncio.wait_for(f(), timeout)
        assert len(await nxt("audio")) == 640; print("ok  receive audio reaches the browser")
        await ws.send_str(json.dumps({"type": "ptt", "on": True})); assert (await nxt("ptt_ack"))["ok"]
        assert gpio() == GPIO3 | GPIO4
        for _ in range(10): await ws.send_bytes(b"\x01\x02" * 320); await asyncio.sleep(0.02)
        await ws.send_str(json.dumps({"type": "ptt", "on": False})); await asyncio.sleep(0.3)
        assert gpio() == GPIO4 and os.path.getsize(out) == 6400; print("ok  PTT keys, microphone audio reaches the radio, PTT releases")
        await ws.send_str(json.dumps({"type": "ptt", "on": True})); await nxt("ptt_ack")
        m = await nxt("tx_stopped"); assert "no audio" in m["reason"] and gpio() == GPIO4; print("ok  silent PTT is dropped:", m["reason"])
        await ws.send_str(json.dumps({"type": "ptt", "on": True})); await nxt("ptt_ack")
        async def talk():
            while True: await ws.send_bytes(bytes(640)); await asyncio.sleep(0.02)
        t = asyncio.create_task(talk()); m = await nxt("tx_stopped", 6); t.cancel()
        assert "limit" in m["reason"] and gpio() == GPIO4; print("ok  transmit time limit:", m["reason"])
        ws2 = await s.ws_connect(base + "/ws")
        await ws.send_str(json.dumps({"type": "ptt", "on": True})); await nxt("ptt_ack")
        await ws2.send_str(json.dumps({"type": "ptt", "on": True}))
        while True:
            m = await ws2.receive()
            if m.type == WSMsgType.TEXT and json.loads(m.data)["type"] == "ptt_ack": assert not json.loads(m.data)["ok"]; break
        print("ok  only one browser can transmit at a time")
        await ws.close(); await asyncio.sleep(0.4); assert gpio() == GPIO4; print("ok  closing the browser releases PTT")
        await ws2.send_str(json.dumps({"type": "power", "on": False})); await asyncio.sleep(0.2); assert gpio() == 0
        await ws2.send_str(json.dumps({"type": "ptt", "on": True}))
        while True:
            m = await ws2.receive()
            if m.type == WSMsgType.TEXT and json.loads(m.data)["type"] == "ptt_ack": assert not json.loads(m.data)["ok"]; break
        assert gpio() == 0; print("ok  radio power off, PTT refused while off")
        await ws2.close()
    await runner.cleanup(); print("ALL TESTS PASSED")
asyncio.run(main())
