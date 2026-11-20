"""URL safety analysis.

SAFE BY DESIGN: this module only reads the URL text. It never opens the link, resolves DNS,
downloads anything or runs scripts. It looks for common phishing signs. A Low result does
NOT prove a site is safe, and a High result is a warning, not proof of an attack.
"""

import ipaddress
import re
from urllib.parse import urlsplit

MAX_URL_LENGTH = 2048


class UrlAnalysisError(ValueError):
    """The text is not a URL we can analyze (message is safe to show to the user)."""


SHORTENERS = {
    "bit.ly", "tinyurl.com", "t.co", "goo.gl", "ow.ly", "is.gd", "buff.ly", "rebrand.ly",
    "cutt.ly", "shorturl.at", "tiny.cc", "rb.gy", "t.ly", "lnkd.in", "s.id",
}

SUSPICIOUS_TLDS = {
    "zip", "mov", "top", "xyz", "click", "country", "gq", "tk", "ml", "cf", "ga",
    "work", "support", "rest", "icu", "monster", "loan", "cyou", "buzz",
}

# Brands often imitated by phishing sites, with a few official domains.
BRANDS = (
    "paypal", "google", "microsoft", "apple", "amazon", "facebook", "instagram", "netflix",
    "whatsapp", "linkedin", "dropbox", "docusign", "outlook", "office365", "icloud",
    "binance", "coinbase", "chase", "wellsfargo", "bankofamerica", "hsbc", "dhl", "fedex", "usps",
)
OFFICIAL_DOMAINS = {
    "paypal.com", "paypal.me", "google.com", "googleapis.com", "googleusercontent.com",
    "microsoft.com", "microsoftonline.com", "live.com", "office.com", "apple.com", "icloud.com",
    "amazon.com", "amazonaws.com", "facebook.com", "fb.com", "instagram.com", "netflix.com",
    "whatsapp.com", "linkedin.com", "dropbox.com", "docusign.com", "docusign.net",
    "binance.com", "coinbase.com", "chase.com", "wellsfargo.com", "bankofamerica.com",
    "hsbc.com", "dhl.com", "fedex.com", "usps.com",
}

KEYWORDS = (
    "login", "signin", "verify", "secure", "account", "update", "confirm", "banking",
    "wallet", "password", "suspended", "unlock", "recover", "billing", "invoice",
)

# Common two-part endings, so "shop.example.co.uk" is read as example.co.uk (small list, not complete).
TWO_PART_SUFFIXES = {
    "co.uk", "org.uk", "ac.uk", "gov.uk", "com.au", "net.au", "org.au", "co.nz", "co.jp",
    "co.in", "com.br", "com.cn", "com.mx", "co.za", "com.tr", "com.pk", "com.sg", "com.hk",
}

_LEET = str.maketrans({"0": "o", "1": "l", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s"})


def _registrable(host: str) -> tuple[str, int]:
    """Return (registered domain, number of subdomain labels). Approximate, no full suffix list."""
    labels = host.split(".")
    if len(labels) >= 3 and ".".join(labels[-2:]) in TWO_PART_SUFFIXES:
        keep = 3
    elif len(labels) >= 2:
        keep = 2
    else:
        keep = len(labels)
    return ".".join(labels[-keep:]), len(labels) - keep


def _parse(raw) -> dict:
    if not isinstance(raw, str):
        raise UrlAnalysisError("Enter a URL.")
    url = raw.strip()
    if not url:
        raise UrlAnalysisError("Enter a URL.")
    if len(url) > MAX_URL_LENGTH:
        raise UrlAnalysisError(f"That URL is too long (maximum {MAX_URL_LENGTH} characters).")
    if re.search(r"[\s\x00-\x1f\x7f]", url):
        raise UrlAnalysisError("The URL contains spaces or control characters.")
    try:
        parts = urlsplit(url)
        host = parts.hostname
        port = parts.port
    except ValueError as exc:
        raise UrlAnalysisError("That does not look like a valid URL.") from exc
    if parts.scheme.lower() not in ("http", "https"):
        raise UrlAnalysisError("Only http:// and https:// URLs can be checked. Include it at the start.")
    if not host:
        raise UrlAnalysisError("The URL has no website address (host name).")

    host = host.rstrip(".")
    unicode_host = not host.isascii()
    if unicode_host:
        try:
            host = host.encode("idna").decode("ascii")
        except UnicodeError as exc:
            raise UrlAnalysisError("The host name contains invalid characters.") from exc
    has_empty_label = ":" not in host and any(not label for label in host.split("."))
    if len(host) > 253 or has_empty_label:
        raise UrlAnalysisError("The host name is not valid.")

    return {
        "scheme": parts.scheme.lower(),
        "host": host.lower(),
        "port": port,
        "userinfo": parts.netloc.rpartition("@")[0] if "@" in parts.netloc else "",
        "path": parts.path,
        "query": parts.query,
        "unicode_host": unicode_host,
        "length": len(url),
        "raw": url,
    }


def _check(name: str, ok: bool, ok_text: str, bad_text: str, points: int) -> dict:
    return {"name": name, "passed": ok, "detail": ok_text if ok else bad_text, "points": 0 if ok else points}


def _ip_kind(host: str):
    try:
        ip = ipaddress.ip_address(host)
        return "ip", ip
    except ValueError:
        pass
    if re.fullmatch(r"\d{6,10}", host) or re.fullmatch(r"0x[0-9a-f]+", host):
        return "numeric", None  # e.g. http://2130706433/ is another way to write 127.0.0.1
    return None, None


def _brand_problem(host: str, registered: str) -> str | None:
    if registered in OFFICIAL_DOMAINS:
        return None
    reg_label = registered.split(".")[0]
    tokens = [t for t in re.split(r"[-.]", host) if t]
    for brand in BRANDS:
        if reg_label == brand:
            continue  # exact brand name on another ending (google.de): cannot tell, so not flagged
        for token in tokens:
            if token == brand:
                return f"'{brand}' appears in the address, but the real website is {registered}."
            if token != brand and token.translate(_LEET) == brand:
                return f"'{token}' imitates '{brand}' by swapping characters."
            if len(brand) >= 6 and brand in token and token != brand:
                return f"The address mixes in the brand name '{brand}', but the real website is {registered}."
    return None


def analyze_url(raw) -> dict:
    """Analyze URL text. Raises UrlAnalysisError for input that is not a usable URL."""
    p = _parse(raw)
    host = p["host"]
    registered, sub_count = _registrable(host)
    checks: list[dict] = []

    checks.append({"name": "Valid URL format", "passed": True, "detail": "The URL could be read correctly.", "points": 0})
    checks.append(_check("Uses HTTPS", p["scheme"] == "https",
                         "The connection would be encrypted.",
                         "Not using HTTPS. Data sent to this site is not encrypted.", 15))

    kind, ip = _ip_kind(host)
    if kind == "ip":
        extra = " It points to a private or local address." if (ip.is_private or ip.is_loopback) else ""
        bad = "The address is an IP number, not a normal domain name." + extra
    else:
        bad = "The address is a number written in a disguised form, not a normal domain name."
    checks.append(_check("Domain name (not an IP address)", kind is None, "The address uses a domain name.", bad, 35))

    userinfo = p["userinfo"]
    if userinfo:
        points = 50 if "." in userinfo else 30
        checks.append(_check("No hidden '@' trick", False, "", "Text before an '@' is ignored by browsers. The real site is after it: "
                             f"{host}.", points))
    else:
        checks.append(_check("No hidden '@' trick", True, "No username part in the address.", "", 0))

    lookalike = p["unicode_host"] or any(label.startswith("xn--") for label in host.split("."))
    checks.append(_check("No look-alike characters", not lookalike,
                         "The address uses plain characters.",
                         "The address uses special (punycode/non-English) characters that can imitate real letters.", 20))

    checks.append(_check("Not a URL shortener", registered not in SHORTENERS,
                         "Not a known link shortener.",
                         "Link shorteners hide the real destination. This tool cannot see where it leads.", 25))

    checks.append(_check("Reasonable number of subdomains", sub_count < 3,
                         "Normal number of subdomains.",
                         f"{sub_count} subdomain levels. Attackers stack subdomains to hide the real domain.", 15))

    brand_msg = _brand_problem(host, registered)
    checks.append(_check("No brand impersonation", brand_msg is None,
                         "No well-known brand name is misused.", brand_msg or "", 45))

    host_words = sorted({w for w in KEYWORDS if w in host})
    checks.append(_check("No suspicious words in the domain", not host_words,
                         "No sensitive words in the domain name.",
                         f"The domain contains: {', '.join(host_words)}.", 10))

    tld = host.rsplit(".", 1)[-1] if kind is None else ""
    checks.append(_check("Common domain ending", tld not in SUSPICIOUS_TLDS,
                         "The domain ending is not on the high-abuse list.",
                         f".{tld} is a domain ending often used for abuse (many legitimate sites exist too).", 10))

    port_ok = p["port"] in (None, 80, 443)
    checks.append(_check("Standard port", port_ok, "No unusual port.", f"Unusual port {p['port']}.", 10))

    hyphens = host.count("-")
    checks.append(_check("Few hyphens in the domain", hyphens < 3, "Normal number of hyphens.",
                         f"{hyphens} hyphens in the domain, common in fake look-alike names.", 10))

    path_query = f"{p['path']}?{p['query']}".lower()
    path_words = sorted({w for w in KEYWORDS if w in path_query})
    enc_count = len(re.findall(r"%[0-9a-fA-F]{2}", p["raw"]))
    length_points = 10 if p["length"] > 200 else 5 if p["length"] > 100 else 0
    shape_bad = []
    if length_points:
        shape_bad.append(f"very long URL ({p['length']} characters)")
    if enc_count >= 4:
        shape_bad.append(f"{enc_count} encoded characters")
    if len(path_words) >= 2:
        shape_bad.append(f"several sensitive words in the path ({', '.join(path_words)})")
    shape_points = length_points + (10 if enc_count >= 4 else 0) + (5 if len(path_words) >= 2 else 0)
    checks.append(_check("Normal URL shape", not shape_bad, "Length, encoding and path look normal.",
                         "Unusual: " + "; ".join(shape_bad) + ".", shape_points))

    embedded = re.search(r"https?(?:://|%3a%2f%2f)", path_query, re.IGNORECASE) is not None
    checks.append(_check("No second URL inside the link", not embedded, "No redirect pattern found.",
                         "The path or query contains another URL, a common redirect trick.", 10))

    score = min(100, sum(c["points"] for c in checks))
    risk = "High" if score >= 45 else "Medium" if score >= 20 else "Low"
    reasons = [c["detail"] for c in checks if not c["passed"]]
    if not reasons:
        reasons = ["No common phishing signs were found. This does not guarantee the site is safe."]

    return {
        "risk": risk,
        "score": score,
        "reasons": reasons,
        "checks": [{"name": c["name"], "passed": c["passed"], "detail": c["detail"]} for c in checks],
        "display_url": storage_safe_url(p),
    }


def storage_safe_url(parsed: dict) -> str:
    """URL without username, query and fragment. Those parts may contain secrets, so they are not stored."""
    port = f":{parsed['port']}" if parsed["port"] else ""
    return f"{parsed['scheme']}://{parsed['host']}{port}{parsed['path']}"[:300]
