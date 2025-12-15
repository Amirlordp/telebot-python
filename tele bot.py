import asyncio
import json
import os
import re
import requests
from datetime import datetime
from urllib.parse import urlparse
from playwright.async_api import async_playwright

# ======================================================
# 🔴 تنظیمات تلگرام
# ======================================================
BOT_TOKEN = "5909378805:AAES928Q_qtbqNK2nMkMV-jkb8VRK4I7oVA"
CHAT_ID = "1378933916"

STATE_FILE = "state.json"
CHECK_INTERVAL = 600  # 10 دقیقه

# ======================================================
# ✅ لیست URL ها (همون لیست خودت)
# ======================================================
urls = [
    "https://fafait.net/product/ram/crucial-cb16gs4800?sku=15150071996",
    "https://fafait.net/product/internal-ssd/silicon-power-ace-a56-512g?sku=15150381195",
    "https://www.markazi.co/product/crucial-8gb-ddr4-3200mhz-laptop",
    "https://fafait.net/product/internal-ssd/westerndigital-green-wds100t3g0a-1tb?sku=15150380502",
    "https://www.markazi.co/product/western-digital-green-480gb",
    "https://fafait.net/product/internal-ssd/westerndigital-green-wds240g3g0a-240gb?sku=15150380547",
    "https://www.markazi.co/product/ram-laptop-crucial-16gb-ddr4-3200mhz",
    "https://fafait.net/product/internal-ssd/silicon-power-a58-128gb?sku=15150380634",
    "https://www.markazi.co/product/western-digital-green-240gb",
    "https://setaregan.co/Product/11466/",
    "https://setaregan.co/Product/11467/",
    "https://fafait.net/product/internal-ssd/westerndigital-green-wds480g3g0a-480gb?sku=15150380598",
    "https://fafait.net/product/ram/crucial-cb8gu3200-8gb?sku=15150071922",
    "https://fafait.net/product/ram/crucial-cb8gs3200?sku=15150071997",
    "https://fafait.net/product/ram/crucial-ct16g4dfra32a-16gb?sku=15150071637",
    "https://shop.sazgar.com/product/wd-green-1tb-wds100t3g0a/",
    "https://shop.sazgar.com/product/wd-green-240gb-wds240g3g0a/",
    "https://www.markazi.co/product/wd-green-1tb",
    "https://setaregan.co/Product/11469/",
    "https://shop.sazgar.com/product/wd-green-sata-ssd-2-5-1tb/",
    "https://shop.sazgar.com/product/wd-green-sata-ssd-2-5-120gb/",
    "https://fafait.net/product/ram/crucial-cb16gu3200-16gb?sku=15150071828",
    "https://fafait.net/product/internal-ssd/silicon-power-ace-a56-1t?sku=15150381194",
    "https://www.markazi.co/product/crucial-8gb-ddr4-3200mhz",
    "https://setaregan.co/Product/9713/",
    "https://setaregan.co/Product/11267/",
]

# ======================================================
# ✅ Telegram
# ======================================================
def send_telegram_message(text):
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    requests.post(
        url,
        json={"chat_id": CHAT_ID, "text": text},
        timeout=10,
    )

# ======================================================
# ✅ State
# ======================================================
def load_state():
    if not os.path.exists(STATE_FILE):
        return {}
    with open(STATE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

# ======================================================
# ✅ Browser Singleton
# ======================================================
async def create_browser():
    p = await async_playwright().start()
    browser = await p.chromium.launch(
        headless=True,
        args=[
            "--disable-blink-features=AutomationControlled",
            "--no-sandbox",
            "--disable-dev-shm-usage",
        ],
    )
    context = await browser.new_context(
        user_agent="Chrome/120.0.0.0",
        locale="fa-IR",
        timezone_id="Asia/Tehran",
    )
    return p, browser, context

# ======================================================
# ✅ Scraper (منطق خودت دست نخورده)
# ======================================================
async def get_product_info(context, url, sem):
    async with sem:
        page = await context.new_page()

        domain = urlparse(url).netloc
        name = "نام پیدا نشد"
        price = "قیمت پیدا نشد"
        site_name = "نامشخص"

        try:
            await page.goto(url, timeout=60000, wait_until="networkidle")
            await asyncio.sleep(1.5)

            name_el = await page.query_selector("h1")
            if name_el:
                name = (await name_el.inner_text()).strip()

            if "markazi.co" in domain:
                site_name = "مرکزی"
                if "ddr" in url.lower():
                    n = page.locator("xpath=/html/body/app-root/app-public-layout/div/app-product-detail/div/div[3]/div/div[3]/div[1]/div[1]/div[1]/h1")
                    if await n.count(): name = (await n.first.inner_text()).strip()
                    p = page.locator("xpath=/html/body/app-root/app-public-layout/div/app-product-detail/div/div[3]/div/div[1]/div/div[2]/div[3]/div/span")
                    if await p.count(): price = re.sub(r"[^\d]", "", (await p.first.inner_text()))
                else:
                    b = await page.query_selector("#base_card")
                    if b:
                        lines = (await b.inner_text()).splitlines()
                        if len(lines) >= 3: price = lines[2].strip()

            elif "setaregan.co" in domain:
                site_name = "ستارگان"
                for sel in ["h1.km-title"]:
                    el = await page.query_selector(sel)
                    if el: name = (await el.inner_text()).strip(); break
                for sel in ["span.km-value.km-base-product-price1"]:
                    el = await page.query_selector(sel)
                    if el: price = (await el.inner_text()).strip(); break

            elif "shop.sazgar.com" in domain:
                site_name = "سازگار"
                el = await page.query_selector(".elementor-widget-container bdi")
                if el: price = await el.inner_text()

            elif "fafait.net" in domain:
                site_name = "فافا"
                el = await page.query_selector(".position-sticky .price")
                if el: price = await el.inner_text()

            print(f"🟢 {name} | {price} | {site_name}")
            return {"name": name, "price": price, "site": site_name}

        except Exception as e:
            print(f"⚠️ {url}: {e}")
            return {"name": name, "price": "خطا", "site": site_name}

        finally:
            await page.close()

# ======================================================
# ✅ Monitor Loop
# ======================================================
async def monitor():
    old = load_state()

    p, browser, context = await create_browser()
    sem = asyncio.Semaphore(3)

    results = {}
    tasks = [get_product_info(context, url, sem) for url in urls]
    data = await asyncio.gather(*tasks)

    for url, info in zip(urls, data):
        results[url] = info

        if url in old and old[url]["price"] != info["price"]:
            msg = (
                f"🔔 تغییر قیمت!\n\n"
                f"🛒 {info['name']}\n"
                f"📍 {info['site']}\n\n"
                f"💰 قبلی: {old[url]['price']}\n"
                f"💰 جدید: {info['price']}\n\n"
                f"{url}\n"
                f"⏰ {datetime.now():%Y-%m-%d %H:%M}"
            )
            send_telegram_message(msg)

    save_state(results)

    await context.close()
    await browser.close()
    await p.stop()

# ==========================
# ✅ Scheduler
# ==========================
async def main():
    while True:
        print("⏳ Checking prices...")
        await monitor()
        print("✅ Done. Sleeping...\n")
        await asyncio.sleep(CHECK_INTERVAL)

asyncio.run(main())
