import json
from urllib.parse import urlparse
from .config import DATA
from .cap import captcha_handler

with open(DATA / "ads_list.json", encoding="utf-8") as f:
    ADS_LIST = json.load(f)
with open(DATA / "banner_list.json", encoding="utf-8") as f:
    BANNER_LIST = json.load(f)

def _blocked(url, domains):
    host = (urlparse(url).hostname or "").lower()
    return any(host == d or host.endswith("." + d) for d in domains)

async def ads_blocker(route, request):
    if _blocked(request.url, ADS_LIST["ads"]):
        await route.abort()
    else:
        await route.fallback()

async def banner_blocker(route, request):
    if _blocked(request.url, BANNER_LIST["banner"]):
        await route.abort()
    else:
        await route.fallback()

async def captcha_blocker(route, request):
    await captcha_handler(route)