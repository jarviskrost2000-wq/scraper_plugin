import asyncio
import re
from dataclasses import dataclass, field
from urllib.parse import parse_qs, urlparse

from playwright.async_api import Route

PATTERNS = [
    "**/recaptcha/api.js*",
    "**/recaptcha/api2/**",
    "**/recaptcha/enterprise.js*",
    "**/recaptcha/enterprise/**",
    "**/hcaptcha.com/**",
    "**/assets.hcaptcha.com/**",
    "**/challenges.cloudflare.com/**",
    "**/cdn-cgi/challenge-platform/**",
]

_HOOK = r"""
;(() => {
  if (window.__capHook) return; window.__capHook = 1;
  const store = (k, t) => {
    if (!t) return;
    (window.__captcha ||= {})[k] = t;
    document.dispatchEvent(new CustomEvent('__captcha', { detail: { kind: k, token: t } }));
  };
  const wrap = (o, k) => {
    if (!o || o.__t) return o;
    o.__t = 1;
    for (const m of ['getResponse', 'execute']) {
      const f = o[m];
      if (typeof f !== 'function') continue;
      o[m] = function (...a) {
        const r = f.apply(this, a);
        if (typeof r === 'string') store(k, r);
        else Promise.resolve(r).then(t => store(k, t)).catch(() => {});
        return r;
      };
    }
    return o;
  };
  const trap = (name) => {
    let cur;
    Object.defineProperty(window, name, {
      configurable: true,
      get: () => cur,
      set: (v) => { cur = wrap(v, name); if (v && v.enterprise) wrap(v.enterprise, name + '.enterprise'); },
    });
  };
  ['grecaptcha', 'hcaptcha', 'turnstile'].forEach(trap);
})();
"""


@dataclass(frozen=True)
class Rule:
    kind: str
    host: re.Pattern[str]
    script: re.Pattern[str] | None
    token: re.Pattern[str]
    passthrough: bool = False          # never rewrite the bytes
    cookie: str | None = None          # capture this Set-Cookie instead of a body field


RULES = [
    Rule("recaptcha",
         re.compile(r"/recaptcha/"),
         re.compile(r"(api\.js|enterprise\.js)", re.I),
         re.compile(r'\[\s*"rresp"\s*,\s*"([^"]+)"')),
    Rule("hcaptcha",
         re.compile(r"hcaptcha\.com"),
         re.compile(r"hcaptcha\.js", re.I),
         re.compile(r'"generated_pass_UUID"\s*:\s*"([^"]+)"')),
    Rule("turnstile",
         re.compile(r"challenges\.cloudflare\.com|cdn-cgi/challenge-platform"),
         re.compile(r"turnstile/v0/api\.js", re.I),
         re.compile(r'"token"\s*:\s*"([^"]+)"'),
         passthrough=True,
         cookie="cf_clearance"),
]

TOKENS: dict[str, str] = {}
SITEKEYS: dict[str, str] = {}
COOKIES: dict[str, str] = {}
_SLOTS: dict[str, asyncio.Event] = {}


def _rule_for(url: str) -> Rule | None:
    return next((r for r in RULES if r.host.search(url)), None)


def _publish(kind: str, token: str) -> None:
    if not token or TOKENS.get(kind) == token:
        return
    TOKENS[kind] = token
    _SLOTS.setdefault(kind, asyncio.Event()).set()


async def captcha_handler(route: Route) -> None:
    req = route.request
    rule = _rule_for(req.url)
    if rule is None:
        await route.fallback()
        return

    qs = parse_qs(urlparse(req.url).query)
    for key in ("sitekey", "render", "k"):
        if qs.get(key) and qs[key][0] not in ("explicit", "onload"):
            SITEKEYS.setdefault(rule.kind, qs[key][0])
            break

    try:
        resp = await route.fetch()
    except Exception:
        await route.fallback()
        return

    # cookies first: cf_clearance is not a body field
    if rule.cookie:
        for h in getattr(resp, "headers_array", []) or []:
            if h["name"].lower() == "set-cookie" and rule.cookie + "=" in h["value"]:
                COOKIES[rule.kind] = h["value"].split(rule.cookie + "=", 1)[1].split(";", 1)[0]

    body: str | None = None
    try:
        if req.post_data:
            m = rule.token.search(req.post_data)
            if m:
                _publish(rule.kind, m.group(1))

        if not rule.passthrough:
            ctype = (resp.headers.get("content-type") or "").lower()
            if "json" in ctype or any(s in req.url for s in ("/reload", "/checkcaptcha", "/checksiteconfig", "/userverify")):
                m = rule.token.search(await resp.text())
                if m:
                    _publish(rule.kind, m.group(1))
            elif rule.script and rule.script.search(req.url) and "javascript" in ctype:
                text = await resp.text()
                if "__capHook" not in text:
                    body = _HOOK + "\n" + text
    except Exception:
        body = None

    if body is None:
        await route.fulfill(response=resp)
        return

    headers = dict(resp.headers)
    headers.pop("content-length", None)
    headers.pop("content-encoding", None)
    await route.fulfill(response=resp, body=body, headers=headers)


async def captcha_wait(kind: str, timeout: float = 120.0) -> str:
    if kind in TOKENS:
        return TOKENS[kind]
    await asyncio.wait_for(_SLOTS.setdefault(kind, asyncio.Event()).wait(), timeout)
    return TOKENS[kind]