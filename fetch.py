"""
fetch.py — فونت‌ها را از گوگل‌فونت و jsDelivr می‌گیرد و کنار همین پوشه می‌گذارد.

چرا: صفحهٔ آزمایشگاه فونت باید بدون اینترنت و بدون فیلترشکن هم کار کند، پس همهٔ
فایل‌ها یک‌بار دانلود و محلی می‌شوند و fonts.css به فایل‌های محلی اشاره می‌کند.

اجرا:  py -3.14 fetch.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import urlparse

import requests

HERE = Path(__file__).resolve().parent
OUT = HERE / "f"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
# فقط این زیرمجموعه‌ها لازم‌اند؛ سیریلیک و یونانی حجم بی‌خود است
KEEP = ("latin", "latin-ext", "arabic")

# خانواده‌های گوگل‌فونت: (نام, وزن‌های خواسته‌شده)
GOOGLE = [
    # فارسی / عربی
    ("Vazirmatn", "400;700"), ("Lalezar", ""), ("Amiri", "400;700"),
    ("Markazi Text", "400;700"), ("Noto Kufi Arabic", "400;700"),
    ("Reem Kufi", "400;700"), ("IBM Plex Sans Arabic", "400;700"),
    ("Cairo", "400;700"), ("Rubik", "400;700"), ("Baloo Bhaijaan 2", "400;700"),
    ("Noto Naskh Arabic", "400;700"), ("Aref Ruqaa", "400;700"),
    ("Noto Nastaliq Urdu", "400;700"), ("Kufam", "400;700"),
    ("Almarai", "400;700"), ("Gulzar", ""),
    # فارسی/عربیِ نمایشی (تیتر و پوستر) — شکلشان کاملاً فرق دارد
    ("Vibes", ""), ("Rakkas", ""), ("Jomhuria", ""), ("Mirza", "400;700"),
    ("Changa", "400;700"), ("El Messiri", "400;700"), ("Katibeh", ""),
    ("Lemonada", "400;700"), ("Qahiri", ""), ("Blaka", ""),
    # لاتین — ترند ۲۰۲۵/۲۰۲۶
    ("Geist", "400;700"), ("Inter", "400;700"), ("Instrument Sans", "400;700"),
    ("Instrument Serif", ""), ("Bricolage Grotesque", "400;700"),
    ("Space Grotesk", "400;700"), ("Plus Jakarta Sans", "400;700"),
    ("Sora", "400;700"), ("Outfit", "400;700"), ("Manrope", "400;700"),
    ("DM Sans", "400;700"), ("Fraunces", "400;700"),
    ("Playfair Display", "400;700"), ("Newsreader", "400;700"),
    ("Host Grotesk", "400;700"), ("Funnel Display", "400;700"),
    ("Gabarito", "400;700"), ("Onest", "400;700"), ("Doto", "400;700"),
    ("Boldonse", ""), ("Anton", ""), ("Archivo Black", ""),
    ("Bodoni Moda", "400;700"), ("Syne", "400;700"),
    # مونواسپیس (کد)
    ("JetBrains Mono", "400;700"), ("Geist Mono", "400;700"),
    ("IBM Plex Mono", "400;700"), ("Space Mono", "400;700"),
    ("Martian Mono", "400;700"), ("Fira Code", "400;700"),
]

# فونت‌های فارسیِ متن‌باز که روی گوگل نیستند: (نام CSS, وزن, نشانی)
# فقط این‌ها variable هستند؛ بقیه فایلِ تک‌وزن‌اند و نباید ۱۰۰–۹۰۰ اعلام شوند
# وگرنه مرورگر برای «بولد» همان فایل نازک را برمی‌دارد.
VARIABLE = {"Estedad"}
DIRECT = [
    ("Estedad", 400, "https://cdn.jsdelivr.net/npm/@fontsource-variable/estedad@5.3.0/files/estedad-arabic-wght-normal.woff2"),
    ("Shabnam", 400, "https://cdn.jsdelivr.net/gh/rastikerdar/shabnam-font@v5.0.1/dist/Shabnam.woff2"),
    ("Shabnam", 700, "https://cdn.jsdelivr.net/gh/rastikerdar/shabnam-font@v5.0.1/dist/Shabnam-Bold.woff2"),
    ("Sahel", 400, "https://cdn.jsdelivr.net/gh/rastikerdar/sahel-font@v3.4.0/dist/Sahel.woff2"),
    ("Sahel", 700, "https://cdn.jsdelivr.net/gh/rastikerdar/sahel-font@v3.4.0/dist/Sahel-Bold.woff2"),
    ("Samim", 400, "https://cdn.jsdelivr.net/gh/rastikerdar/samim-font@v4.0.5/dist/Samim.woff2"),
    ("Samim", 700, "https://cdn.jsdelivr.net/gh/rastikerdar/samim-font@v4.0.5/dist/Samim-Bold.woff2"),
    ("Gandom", 400, "https://cdn.jsdelivr.net/gh/rastikerdar/gandom-font@0.8/dist/Gandom.woff2"),
    ("Nahid", 400, "https://raw.githubusercontent.com/rastikerdar/nahid-font/master/dist/Nahid.woff2"),
    ("Parastoo", 400, "https://raw.githubusercontent.com/rastikerdar/parastoo-font/master/dist/Parastoo.woff2"),
    ("Parastoo", 700, "https://raw.githubusercontent.com/rastikerdar/parastoo-font/master/dist/Parastoo-Bold.woff2"),
    ("Tanha", 400, "https://raw.githubusercontent.com/rastikerdar/tanha-font/master/dist/Tanha.woff2"),
    ("Vazir Code", 400, "https://raw.githubusercontent.com/rastikerdar/vazir-code-font/master/dist/Vazir-Code.woff2"),
]


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def get(url: str) -> bytes | None:
    try:
        r = requests.get(url, headers={"User-Agent": UA}, timeout=40)
        return r.content if r.status_code == 200 else None
    except Exception as exc:
        print("   ! ", str(exc)[:90])
        return None


def google_css(family: str, weights: str) -> str | None:
    fam = family.replace(" ", "+")
    q = f"{fam}:wght@{weights}" if weights else fam
    for url in (f"https://fonts.googleapis.com/css2?family={q}&display=swap",
                f"https://fonts.googleapis.com/css2?family={fam}&display=swap"):
        raw = get(url)
        if raw:
            return raw.decode("utf-8", "replace")
    return None


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    css_parts: list[str] = ["/* ساختهٔ fetch.py — دست‌نویس نیست */\n"]
    ok = fail = 0

    for family, weights in GOOGLE:
        css = google_css(family, weights)
        if not css:
            print(f"[×] {family}: CSS نیامد")
            fail += 1
            continue
        # هر بلوک: /* subset */ @font-face {...}
        blocks = re.findall(r"/\*\s*([\w-]+)\s*\*/\s*(@font-face\s*\{.*?\})", css, re.S)
        kept = 0
        for subset, block in blocks:
            if subset not in KEEP:
                continue
            m = re.search(r"url\((https://fonts\.gstatic\.com/[^)]+)\)", block)
            if not m:
                continue
            wm = re.search(r"font-weight:\s*([^;]+);", block)
            wtag = (wm.group(1).strip().replace(" ", "-") if wm else "400")
            name = f"{slug(family)}-{subset}-{wtag}.woff2"
            path = OUT / name
            if not path.is_file():
                data = get(m.group(1))
                if not data:
                    continue
                path.write_bytes(data)
            css_parts.append(block.replace(m.group(1), f"f/{name}").strip() + "\n")
            kept += 1
        print(f"[{'✓' if kept else '×'}] {family}: {kept} فایل")
        ok += bool(kept)
        fail += (not kept)

    for family, weight, url in DIRECT:
        name = f"{slug(family)}-{weight}.woff2"
        path = OUT / name
        if not path.is_file():
            data = get(url)
            if not data:
                print(f"[×] {family} {weight}")
                fail += 1
                continue
            path.write_bytes(data)
        css_parts.append(
            "@font-face {\n"
            f"  font-family: '{family}';\n  font-style: normal;\n"
            f"  font-weight: {'100 900' if family in VARIABLE else weight};\n"
            f"  font-display: swap;\n  src: url(f/{name}) format('woff2');\n}}\n")
        print(f"[✓] {family} {weight}")
        ok += 1

    (HERE / "fonts.css").write_text("\n".join(css_parts), encoding="utf-8")
    total = sum(p.stat().st_size for p in OUT.glob("*.woff2"))
    print(f"\nخانواده‌های موفق: {ok} — ناموفق: {fail}")
    print(f"فایل‌ها: {len(list(OUT.glob('*.woff2')))} — حجم: {total/1024:.0f} کیلوبایت")
    return 0


if __name__ == "__main__":
    sys.exit(main())
