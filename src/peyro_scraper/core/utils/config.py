import os, random, sys
from pathlib import Path

FROZEN = getattr(sys, "frozen", False)
ROOT = Path(sys._MEIPASS) if FROZEN else Path(__file__).resolve().parents[2]
SCRAPE = "scrape"
DATA = ROOT / "scraper/data"
ADAPTERS = ROOT / "scraper/adapters"
DOM_WATCHER = ROOT / "scraper/core/utils/dom"
if FROZEN:
    APP_DIR = Path(os.environ.get("LOCALAPPDATA", Path.home())) / "PeyroScraper"
    OUTPUT = Path.home() / "Documents" / "Peyro Scraper"
else:
    APP_DIR = ROOT
    OUTPUT = ROOT / "Peyro" / "Web_Scraper"

def find_chrome():
    for base in (os.environ.get("PROGRAMFILES"), os.environ.get("PROGRAMFILES(X86)"), os.environ.get("LOCALAPPDATA")):
        if base:
            exe = Path(base) / "Google" / "Chrome" / "Application" / "chrome.exe"
            if exe.exists():
                return str(exe)
    return r"C:\Program Files\Google\Chrome\Application\chrome.exe"

GLOBAL_TIMEOUT = 180000
CHROME = find_chrome()
PORT = 9222
PROFILE = str(APP_DIR / "mydata")
URL = "http://127.0.0.1"
USER_AGENT = "PeyroScraper/1.0 (jarviskrost2000@gmail.com)"

# pdf look (matches the app theme). Segoe UI ships with Windows and covers accents/Cyrillic/Greek
FONT_REGULAR = r"C:\Windows\Fonts\segoeui.ttf"
FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
PDF_ACCENT = "#5C73FF"
PDF_MUTED = "#6B7390"

def rand_xy():
    return random.randint(200, 800), random.randint(200, 600)

def scroll_delay():
    return random.uniform(0.6, 1.5)

def typing_delay():
    return random.randint(40, 150)

def fill(args, query):
    # replaces {query} everywhere: strings, dicts and lists (nested too)
    if isinstance(args, str):
        return args.replace("{query}", query)
    if isinstance(args, dict):
        return {k: fill(v, query) for k, v in args.items()}
    if isinstance(args, list):
        return [fill(v, query) for v in args]
    return args
