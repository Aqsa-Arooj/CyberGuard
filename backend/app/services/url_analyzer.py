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

# Endings that big brands really use for regional sites (google.de, amazon.co.uk). A brand name on one
# of these is NOT flagged, because this tool cannot verify ownership. Any other ending is "unverified".
BRAND_REGIONAL_ENDINGS = {
    "de", "fr", "it", "es", "nl", "se", "ch", "at", "be", "pl", "ie", "ca", "jp", "kr", "in", "au", "br",
    "mx", "cn", "uk", "co.uk", "co.jp", "co.in", "com.au", "com.br", "com.cn", "com.mx", "co.nz",
    "co.za", "com.tr", "com.sg", "com.hk",
}

# Names that refer to the local machine or a private network (host names are lower-cased first).
LOCAL_HOSTNAMES = {"localhost", "localhost.localdomain", "ip6-localhost", "ip6-loopback", "broadcasthost"}
LOCAL_SUFFIXES = (".localhost", ".local", ".localdomain", ".internal", ".lan", ".home.arpa", ".intranet", ".corp")
# Public wildcard-DNS services: "127.0.0.1.nip.io" is an ordinary-looking name that points to any IP.
WILDCARD_DNS = {"nip.io", "sslip.io", "xip.io", "localtest.me", "lvh.me", "traefik.me"}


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
    try:
        _ip_kind(host.lower())
    except ValueError as exc:  # ends in a number but is not a valid IPv4 address (e.g. 1.2.3.4.5, 999.1.1.1)
        raise UrlAnalysisError("The host name looks like an IP address but is not valid.") from exc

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


_DEC = re.compile(r"[1-9][0-9]*|0")
_HEX = re.compile(r"0x[0-9a-f]*")
_OCT = re.compile(r"0[0-7]+")


def _ipv4_part(label: str):
    """One part of an address the way browsers read it: 0x.. hex, leading 0 octal, otherwise decimal."""
    if _HEX.fullmatch(label):
        return int(label[2:] or "0", 16)
    if _OCT.fullmatch(label):
        return int(label, 8)
    if _DEC.fullmatch(label):
        return int(label)
    return None


def _browser_ipv4(host: str):
    """Return the IPv4 address a browser would connect to for this host text, or None if it is not a
    number-style host. Pure arithmetic on the text: no DNS lookup. Raises ValueError for a host that
    ends in a number but is not a valid address (browsers refuse those too)."""
    labels = host.split(".")
    last = labels[-1]
    if not (last.isdigit() or _HEX.fullmatch(last)):
        return None  # ends in a normal word, so it is an ordinary host name
    if len(labels) > 4:
        raise ValueError("too many parts")
    values = [_ipv4_part(label) for label in labels]
    if any(v is None for v in values):
        raise ValueError("bad digit")
    *head, tail = values
    if any(v > 255 for v in head) or tail >= 256 ** (5 - len(labels)):
        raise ValueError("part out of range")
    number = tail
    for i, v in enumerate(head):
        number += v << (8 * (3 - i))
    return ipaddress.IPv4Address(number)


def _ip_kind(host: str):
    """Return (kind, ip). kind is None (a name), "ip" (plain IP) or "numeric" (an IPv4 written in a
    disguised form such as 2130706433, 0x7f.0.0.1 or 0177.0.0.1, which browsers treat as 127.0.0.1)."""
    if ":" in host:
        try:
            return "ip", ipaddress.IPv6Address(host)
        except ValueError:
            return None, None
    ip = _browser_ipv4(host)
    if ip is None:
        return None, None
    return ("ip" if str(ip) == host else "numeric"), ip


def _address_scope(ip) -> str | None:
    """Describe a non-public address (None if it is an ordinary public one)."""
    if getattr(ip, "ipv4_mapped", None) is not None:
        ip = ip.ipv4_mapped
    if ip.is_loopback:
        return "loopback (your own device)"
    if ip.is_unspecified:
        return "unspecified (0.0.0.0 style, refers to this device)"
    if ip.is_link_local:
        return "link-local"
    if ip.is_multicast:
        return "multicast"
    if ip.is_private:
        return "private network"
    if not ip.is_global:
        return "reserved or non-public"
    return None


def _local_hostname_reason(host: str, registered: str) -> str | None:
    if host in LOCAL_HOSTNAMES or host.endswith(".localhost"):
        return "localhost refers to your own device"
    if host.endswith(LOCAL_SUFFIXES):
        return "this ending is used for local or private networks"
    if "." not in host:
        return "a single-word host name only works inside a local network"
    if registered in WILDCARD_DNS:
        return f"{registered} is a wildcard DNS service that can point any name at any IP address, including local ones"
    return None


def _brand_home(brand: str) -> str | None:
    return next((d for d in sorted(OFFICIAL_DOMAINS) if d.split(".")[0] == brand), None)


def _brand_problem(host: str, registered: str) -> tuple[str, int] | None:
    """Return (message, points) when the host uses a brand name without being that brand's known domain.
    Wording stays careful: this tool cannot verify who owns a domain."""
    if registered in OFFICIAL_DOMAINS:
        return None
    reg_label, _, ending = registered.partition(".")
    tokens = [t for t in re.split(r"[-.]", host) if t]
    for brand in BRANDS:
        home = _brand_home(brand)
        home_text = f" (the brand's known site is {home})" if home else ""
        if reg_label == brand:
            if ending in BRAND_REGIONAL_ENDINGS:
                continue  # google.de, amazon.co.uk: a regional ending brands really use
            return (f"Unverified brand-like domain: {registered} is exactly the name '{brand}' on an ending the "
                    f"brand is not known to use{home_text}. Check the address carefully before trusting it.", 25)
        for token in tokens:
            if token == brand:
                return (f"Unverified brand-like domain: '{brand}' appears in the address, but the site is "
                        f"{registered}{home_text}.", 45)
            if token.translate(_LEET) == brand:
                return (f"Unverified brand-like domain: '{token}' imitates '{brand}' by swapping characters; "
                        f"the site is {registered}{home_text}.", 45)
            if len(brand) >= 6 and brand in token:
                return (f"Unverified brand-like domain: the address mixes in the brand name '{brand}', but the "
                        f"site is {registered}{home_text}.", 45)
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
        bad = "The address is an IP number, not a normal domain name."
        ip_points = 35
    else:
        bad = (f"The address is an IP number written in a disguised form (browsers read it as {ip}), "
               "not a normal domain name.")
        ip_points = 45
    checks.append(_check("Domain name (not an IP address)", kind is None, "The address uses a domain name.", bad, ip_points))

    if kind is not None:
        scope = _address_scope(ip)
        local_reason = f"it is a {scope} address" if scope else None
    else:
        local_reason = _local_hostname_reason(host, registered)
    checks.append(_check("Not a local or private address", local_reason is None,
                         "The address does not point to a local or private network.",
                         f"This address points to a local or private network ({local_reason}). A link sent to you "
                         "should not lead there; real websites use public addresses.", 30))

    userinfo = p["userinfo"]
    if userinfo:
        points = 50 if "." in userinfo else 30
        fake = " The text before the '@' looks like a website name, which is a common trick." if "." in userinfo else ""
        checks.append(_check("No hidden '@' trick", False, "", "Text before an '@' is ignored by browsers. The real site is after it: "
                             f"{host}.{fake}", points))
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

    brand = _brand_problem(host, registered) if kind is None else None
    checks.append(_check("No brand impersonation", brand is None,
                         "No well-known brand name is misused.", brand[0] if brand else "", brand[1] if brand else 0))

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
