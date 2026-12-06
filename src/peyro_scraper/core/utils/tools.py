from .watchers import ads_blocker, banner_blocker, captcha_blocker, ADS_LIST
from .config import *
from contextlib import asynccontextmanager
from playwright.async_api import async_playwright, TimeoutError as PWTimeout
import json, os, re, subprocess, asyncio, httpx, urllib.request, time, fitz


def _load_js(name, **consts):
    # the page can't import local files, so the json is injected as constants above the script
    head = "".join(f"const {k} = {json.dumps(v)};\n" for k, v in consts.items())
    with open(DOM_WATCHER / name, "r", encoding="utf-8") as f:
        return "(() => {\n" + head + f.read() + "\n})();"

with open(DATA / "tcc.json", "r", encoding="utf-8") as f:
    _TCC_WORDS = json.load(f)["tcc"]

ads_js = _load_js("ads_blocker.js", ADS_CFG=ADS_LIST)
tcc_js = _load_js("tcc.js", TCC_WORDS=_TCC_WORDS)

def _cdp_up():
    try:
        urllib.request.urlopen(f"{URL}:{PORT}/json/version", timeout=1)
        return True
    except Exception:
        return False

async def ensure_chrome():
    if not os.path.exists(CHROME):
        raise RuntimeError("Google Chrome was not found. Install Chrome and try again.")
    if await asyncio.to_thread(_cdp_up):
        return 
    subprocess.Popen([
        CHROME,
        f"--remote-debugging-port={PORT}",
        f"--user-data-dir={PROFILE}",
        "--no-first-run",
        "--no-default-browser-check",
    ])
    for _ in range(30):
        if await asyncio.to_thread(_cdp_up):
            return
        await asyncio.sleep(0.5)
    raise RuntimeError("chrome did not start with cdp")

@asynccontextmanager
async def open_tab(url):
    async with async_playwright() as p:
        await ensure_chrome()
        browser = await p.chromium.connect_over_cdp(f"{URL}:{PORT}")
        context = browser.contexts[0]
        await context.route("**/*", ads_blocker)
        await context.route("**/*", banner_blocker)
        await context.route("**/recaptcha/**", captcha_blocker)
        await context.route("**/hcaptcha.com/**", captcha_blocker)
        await context.add_init_script(ads_js)
        await context.add_init_script(tcc_js)

        page = await context.new_page()
        page.set_default_timeout(GLOBAL_TIMEOUT)
        try:
            await page.goto(url, wait_until="domcontentloaded")
            try:
                await page.wait_for_load_state("networkidle", timeout=10000)
            except PWTimeout:
                pass
            yield page
        finally:
            await page.close()

class Browser_Tools:
    def __init__(self, page):
        self.page = page
        
    async def panel(self, selector, timeout=20000):
        container = await self.page.locator(selector).first
        await container.wait_for(state="visible", timeout=timeout)
        return container
        
    async def scrape(self, elements, selector):
        container = await self.panel(selector)
        path = f"{DATA}/{SCRAPE}.jsonl"
        with open(path, "a", ensure_ascii=False) as f:
            for element in elements:
                matches = container.locator(element)
                texts = [t.strip()for t in await matches.all_inner_text() if t.strip()]
                if not texts:
                    f.write({"element": element, "text": None})
                elif len(texts) == 1:
                    f.write({"element": element, "text": texts[0]})
                else:
                    f.write({"element": element, "text": texts})
                     
    async def scroll(self):
        height = await self.page.evaluate("window.innerHeight")
        x, y = rand_xy()
        await self.page.mouse.move(x, y, steps=15)
        await self.page.mouse.wheel(0, height)
        await asyncio.sleep(scroll_delay())
        
    async def query(self, query, selector):
        await self.page.locator(selector).first.click()
        for ch in query:
            await self.page.keyboard.type(ch)
            await asyncio.sleep(typing_delay() / 1000)
        try:
            async with self.page.expect_navigation(timeout=15000):
                await self.page.keyboard.press("Enter")
        except PWTimeout:
            pass
        
class Api_Tools:
    def __init__(self):
        self.client = httpx.AsyncClient
        
    def close(self):
        self.client.aclose()
        
    async def extract(self, url, query):
        #store in a dict just like scrape did
        pass
        
class Create_PDF:
    def __init__(self):
        self.doc = fitz.open()
        self.page = self.doc.new_page(width=595, height=842)
        self.y = 80
    def add_section(self, element, body):
        self.page.insert_text((70, self.y), element, fontsize=20, color=(0,0,0))
        self.y += 30
        self.page.insert_text((70, self.y), body, fontsize=12)
        self.y += 60 
    def save(self, filename):
        storage_path = f"{OUTPUT}/{filename}.pdf"
        self.doc.save(storage_path)
        self.doc.close()
        return storage_path