"""shot.py — چند نمای صفحه را با CDP می‌گیرد تا مطمئن شویم همه‌چیز درست دیده می‌شود."""
import asyncio, json, subprocess, sys, tempfile, time
from pathlib import Path
import requests, websockets

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
URL = "http://127.0.0.1:8899/index.html"
PORT = 9333
TMP = Path(tempfile.gettempdir())


async def main() -> None:
    prof = TMP / "fl_cdp"
    p = subprocess.Popen([CHROME, "--headless=new", "--disable-gpu", "--no-sandbox",
                          "--hide-scrollbars", f"--remote-debugging-port={PORT}",
                          f"--user-data-dir={prof}", URL])
    ws = None
    for _ in range(40):
        try:
            ws = [t for t in requests.get(f"http://127.0.0.1:{PORT}/json").json()
                  if t["type"] == "page"][0]["webSocketDebuggerUrl"]
            break
        except Exception:
            time.sleep(0.5)
    assert ws, "chrome بالا نیامد"
    async with websockets.connect(ws, max_size=60_000_000) as c:
        i = 0

        async def send(method, **params):
            nonlocal i
            i += 1
            await c.send(json.dumps({"id": i, "method": method, "params": params}))
            while True:
                m = json.loads(await c.recv())
                if m.get("id") == i:
                    return m.get("result", {})

        async def js(expr):
            r = await send("Runtime.evaluate", expression=expr, awaitPromise=True,
                           returnByValue=True)
            return r.get("result", {}).get("value")

        await send("Page.enable")
        await send("Runtime.enable")
        time.sleep(4)

        for name, w, h, expr in SHOTS:
            if len(sys.argv) > 1 and name not in sys.argv[1:]:
                continue
            await send("Emulation.setDeviceMetricsOverride", width=1300, height=h,
                       deviceScaleFactor=1, mobile=False)
            await js(expr)
            time.sleep(2.5)
            r = await send("Page.captureScreenshot", format="png")
            out = TMP / f"fl_{name}.png"
            out.write_bytes(__import__("base64").b64decode(r["data"]))
            print(name, out.stat().st_size, "bytes")

        bad = await js("[...document.querySelectorAll('.load.no2')]"
                       ".map(e=>e.dataset.n).join(',')")
        print("نیامده‌ها:", bad or "هیچ")
    p.terminate()


SHOTS = [
    ("calli", 1300, 2600, "cat='fa-calli';onlyPicks=false;chips();render();1"),
    ("disp", 1300, 2600, "cat='fa-disp';chips();render();1"),
    ("kufi", 1300, 1900, "cat='fa-kufi';chips();render();1"),
    ("naskh", 1300, 1900, "cat='fa-naskh';chips();render();1"),
    ("modern", 1300, 2400, "cat='fa-modern';chips();render();1"),
    ("mono", 1300, 2600, "cat='mono';chips();render();1"),
    ("serif", 1300, 2200, "cat='en-serif';chips();render();1"),
    ("endisp", 1300, 1900, "cat='en-disp';chips();render();1"),
    ("sans", 1300, 2600, "cat='en-sans';chips();render();1"),
    ("cmp", 1300, 2400,
     "cat='all';chips();render();grid.classList.add('cmp');"
     "document.documentElement.style.setProperty('--sz','70px');1"),
    ("cmpcalli", 1300, 900,
     "cat='fa-calli';chips();render();grid.classList.add('cmp');"
     "document.documentElement.style.setProperty('--sz','70px');1"),
    ("dark", 1300, 1600,
     "grid.classList.remove('cmp');document.documentElement.dataset.theme='dark';"
     "cat='fa-body';chips();render();"
     "free.value='کلینیک دندان‌پزشکی لبخند';render();1"),
]

if __name__ == "__main__":
    asyncio.run(main())
    sys.exit(0)
