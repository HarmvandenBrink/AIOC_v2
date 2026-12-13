#!/usr/bin/env python3
"""Browser test of the K1 Link pages against the host build (see README.md in this folder).

    python3 test_page.py build/k1link_host_test.elf [path-to-chrome]

Opens the real pages in headless Chrome with a simulated microphone: signs in, starts audio, switches the radio on,
transmits with the button and with the space bar, and changes a setting.  Checks what the page shows and what the
simulated radio did.  Needs: pip install playwright, and Chrome or Chromium.
Copyright (c) 2026 Innoshift B.V., MIT License."""
import asyncio, re, sys, time
from playwright.async_api import async_playwright

BASE = "http://localhost:8080"          # localhost counts as a secure page, so the microphone and the Secure cookie work
PASSWORD = "correct horse 1"
events, results, problems = [], [], []


def check(name, ok, detail=""):
    results.append((name, bool(ok)))
    print(("PASS  " if ok else "FAIL  ") + name + (("   [" + str(detail) + "]") if detail and not ok else ""), flush=True)


async def read_events(proc):
    while True:
        line = await proc.stdout.readline()
        if not line:
            return
        line = line.decode(errors="replace").strip()
        if line.startswith("EVENT"):
            events.append(line)


def last_event(prefix):
    return next((e for e in reversed(events) if e.startswith("EVENT " + prefix)), None)


async def until(cond, timeout=5.0):
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if cond():
            return True
        await asyncio.sleep(0.05)
    return cond()


async def main(binary, chrome):
    proc = await asyncio.create_subprocess_exec(binary, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.STDOUT)
    asyncio.create_task(read_events(proc))
    await until(lambda: last_event("ready"), 8.0)
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(executable_path=chrome, headless=True, args=[
                "--use-fake-ui-for-media-stream", "--use-fake-device-for-media-stream", "--no-sandbox",
                "--disable-background-networking", "--disable-component-update", "--no-first-run"])
            page = await (await browser.new_context()).new_page()
            page.on("pageerror", lambda e: problems.append("page error: %s" % e))
            page.on("console", lambda m: problems.append("console: " + m.text) if m.type == "error" and "favicon" not in m.text else None)
            page.on("dialog", lambda d: asyncio.create_task(d.accept()))
            text = lambda sel: page.text_content(sel)

            await page.goto(BASE + "/")
            check("opening the page without sign-in shows the sign-in page", page.url.endswith("/login"), page.url)
            await page.fill("#pw", "wrong password")
            await page.press("#pw", "Enter")
            await page.wait_for_url("**/login?failed")
            check("wrong password: message on the sign-in page", "Wrong password" in (await text("#msg")))
            await page.fill("#pw", PASSWORD)
            await page.press("#pw", "Enter")
            await page.wait_for_url(BASE + "/")
            await page.wait_for_function("document.getElementById('conn').textContent === 'connected'", timeout=8000)
            check("right password: operating page connects", True)
            await page.wait_for_function("document.getElementById('info').textContent.includes('V')", timeout=5000)
            info = await text("#info")
            check("status line shows supply voltage and version", "13.8 V" in info and "v0.1.0" in info, info)
            check("state shows receiving, level meter moves", (await text("#state")) == "receiving" and abs(float(await page.get_attribute("#level", "value") or await page.evaluate("document.getElementById('level').value")) - 0.12) < 0.01)
            check("talk button is off until audio is started", await page.is_disabled("#ptt"))

            await page.click("#start")
            await page.wait_for_function("document.getElementById('start').style.display === 'none'")
            await asyncio.sleep(0.8)
            check("audio starts with the microphone", (await text("#msg")) == "", await text("#msg"))
            check("received audio is being played", await page.evaluate("playTime > 0 && ctx.sampleRate === 16000"))
            check("talk button stays off while the radio is off", await page.is_disabled("#ptt") and "switch on" in (await text("#power")))
            await page.click("#power")
            await page.wait_for_function("document.getElementById('power').textContent.includes('switch off')")
            check("radio power button switches the radio on", last_event("power") == "EVENT power=1" and not await page.is_disabled("#ptt"))

            box = await page.locator("#ptt").bounding_box()
            await page.mouse.move(box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
            await page.mouse.down()
            ok = await until(lambda: last_event("ptt=") == "EVENT ptt=1")
            await page.wait_for_function("document.getElementById('state').textContent === 'transmitting'", timeout=3000)
            check("holding the button transmits", ok and "tx" in (await page.get_attribute("#ptt", "class")) and "s left" in (await text("#timer")))
            await asyncio.sleep(1.5)
            await page.mouse.up()
            ok = await until(lambda: (last_event("ptt=") or "").startswith("EVENT ptt=0"))
            n = int(re.search(r"tx_samples=(\d+)", last_event("ptt=0") or "tx_samples=0").group(1))
            check("releasing stops; about 1.5 s of microphone audio reached the radio (%d samples)" % n, ok and 16000 <= n <= 30000, n)
            await page.wait_for_function("document.getElementById('state').textContent !== 'transmitting'", timeout=3000)

            await page.wait_for_function("!document.getElementById('ptt').disabled", timeout=3000)
            await page.keyboard.down("Space")
            ok = await until(lambda: last_event("ptt=") == "EVENT ptt=1")
            await asyncio.sleep(0.6)
            await page.keyboard.up("Space")
            ok2 = await until(lambda: (last_event("ptt=") or "").startswith("EVENT ptt=0"))
            check("the space bar transmits too", ok and ok2)

            await page.wait_for_function("!document.getElementById('ptt').disabled", timeout=3000)
            count = len([e for e in events if e.startswith("EVENT ptt=")])
            await page.mouse.down()
            await until(lambda: last_event("ptt=") == "EVENT ptt=1")
            await asyncio.sleep(0.5)
            await page.mouse.up()                                    # release and press again at once, within the tail
            await asyncio.sleep(0.05)
            await page.mouse.down()
            await asyncio.sleep(1.2)
            state = await text("#state")
            switched = len([e for e in events if e.startswith("EVENT ptt=")]) - count
            await page.mouse.up()
            ok = await until(lambda: (last_event("ptt=") or "").startswith("EVENT ptt=0"))
            n = int(re.search(r"tx_samples=(\d+)", last_event("ptt=0") or "tx_samples=0").group(1))
            check("pressing again right after release continues the same transmission (%d samples)" % n, ok and state == "transmitting" and switched == 1 and n > 22000, (state, switched, n))

            await page.click("#power")                               # asks for confirmation; accepted by the dialog handler
            await page.wait_for_function("document.getElementById('power').textContent.includes('switch on')")
            check("radio power button switches the radio off after confirmation", last_event("power") == "EVENT power=0")

            await page.click("text=Settings")
            await page.wait_for_url("**/settings")
            await page.wait_for_function("document.getElementById('tx_timeout').value !== ''")
            vals = await page.evaluate("['tx_timeout','rx_gain','tx_atten','hostname','ssid'].map(k => document.getElementById(k).value)")
            check("settings page shows the stored values", vals == ["120", "18", "12", "k1link", 'test "net"'], vals)
            await page.fill("#tx_atten", "20")
            await page.select_option("#rx_gain", "24")
            await page.click("button[type=submit]")
            await page.wait_for_function("document.getElementById('msg').textContent !== ''")
            check("saving settings", (await text("#msg")) == "Saved." and last_event("gains") == "EVENT gains rx_gain=24 tx_atten=20", (await text("#msg"), last_event("gains")))
            await page.reload()
            await page.wait_for_function("document.getElementById('tx_atten').value !== ''")
            check("saved values come back after a reload", (await page.input_value("#tx_atten")) == "20" and (await page.input_value("#rx_gain")) == "24")
            check("no script errors in the browser", not problems, problems)
            await browser.close()
    finally:
        if proc.returncode is None:
            proc.terminate()
        await proc.wait()
    failed = [n for n, ok in results if not ok]
    print("\n%d checks, %d failed" % (len(results), len(failed)))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "build/k1link_host_test.elf",
                              sys.argv[2] if len(sys.argv) > 2 else "/usr/bin/google-chrome")))
