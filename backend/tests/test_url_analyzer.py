import socket

import pytest

from app.services.url_analyzer import MAX_URL_LENGTH, UrlAnalysisError, analyze_url


def risk(url):
    return analyze_url(url)["risk"]


# ---- valid and invalid input ---------------------------------------------------------

@pytest.mark.parametrize("bad", [
    "", "   ", "example.com", "ftp://example.com", "javascript:alert(1)", "data:text/html,hi",
    "file:///etc/passwd", "http://", "https:///path", "http://exa mple.com", "http://example.com/\nx",
    "http://[::1", "http://example.com:99999", "http://example.com:abc", "https://a..b.com",
    "x" * (MAX_URL_LENGTH + 1), None, 123,
])
def test_invalid_input_is_rejected(bad):
    with pytest.raises(UrlAnalysisError):
        analyze_url(bad)


def test_invalid_error_messages_are_user_safe():
    with pytest.raises(UrlAnalysisError) as e:
        analyze_url("javascript:alert(1)")
    assert "http" in str(e.value)


@pytest.mark.parametrize("good", [
    "https://www.example.com", "http://example.com/path?x=1#top", "HTTPS://EXAMPLE.COM",
    "https://example.com:8443/", "https://[2001:db8::1]/", "  https://example.com  ",
])
def test_valid_urls_are_analyzed(good):
    r = analyze_url(good)
    assert r["risk"] in ("Low", "Medium", "High")
    assert r["checks"][0]["name"] == "Valid URL format"


# ---- result shape --------------------------------------------------------------------

def test_result_has_all_fields_and_checks_are_listed():
    r = analyze_url("https://www.example.com")
    assert set(r) == {"risk", "score", "reasons", "checks", "display_url"}
    assert len(r["checks"]) >= 12
    assert all(set(c) == {"name", "passed", "detail"} for c in r["checks"])
    assert r["reasons"]


def test_clean_https_url_is_low_with_zero_score():
    r = analyze_url("https://www.example.com/about")
    assert (r["risk"], r["score"]) == ("Low", 0)
    assert all(c["passed"] for c in r["checks"])


# ---- suspicious patterns -------------------------------------------------------------

def check(url, name):
    return next(c for c in analyze_url(url)["checks"] if c["name"] == name)


def test_http_is_flagged():
    assert not check("http://example.com", "Uses HTTPS")["passed"]
    assert check("https://example.com", "Uses HTTPS")["passed"]
    assert risk("http://example.com") == "Low"  # lack of HTTPS alone is not enough for High


@pytest.mark.parametrize("url", [
    "http://192.168.1.1/login", "https://8.8.8.8/", "http://2130706433/", "http://0x7f000001/",
    "http://[2001:db8::1]/",
])
def test_ip_address_urls_are_flagged(url):
    assert not check(url, "Domain name (not an IP address)")["passed"]


def test_ip_with_http_is_high():
    assert risk("http://192.168.1.1/login") == "High"


def test_private_ip_is_mentioned():
    assert "private" in check("http://10.0.0.5/", "Domain name (not an IP address)")["detail"]


@pytest.mark.parametrize("url", ["https://bit.ly/abc123", "http://tinyurl.com/x", "https://t.co/abc"])
def test_shorteners_are_medium(url):
    assert not check(url, "Not a URL shortener")["passed"]
    assert risk(url) in ("Medium", "High")


def test_userinfo_at_trick():
    c = check("https://google.com@evil.example/login", "No hidden '@' trick")
    assert not c["passed"] and "evil.example" in c["detail"]
    assert risk("https://google.com@evil.example/login") == "High"
    assert check("https://example.com", "No hidden '@' trick")["passed"]


def test_punycode_and_unicode_hosts_are_flagged():
    assert not check("https://xn--pypal-4ve.com", "No look-alike characters")["passed"]
    assert not check("https://pаypal.com", "No look-alike characters")["passed"]  # Cyrillic 'а'
    assert risk("https://xn--pypal-4ve.com") in ("Medium", "High")


@pytest.mark.parametrize("url", [
    "https://paypal.com.verify-account.example/signin",
    "https://paypal-login.com/",
    "https://secure-paypal.net/",
    "https://paypa1.com/login",
    "https://g00gle.com/",
    "https://mypaypal.com/",
    "https://login.microsoft.evil.example/",
])
def test_brand_impersonation_is_high(url):
    assert not check(url, "No brand impersonation")["passed"]
    assert risk(url) == "High"


@pytest.mark.parametrize("url", [
    "https://www.paypal.com/signin", "https://accounts.google.com/", "https://login.microsoftonline.com/",
    "https://storage.googleapis.com/x", "https://s3.amazonaws.com/", "https://www.google.de/",
])
def test_real_brand_domains_are_not_flagged_as_impersonation(url):
    assert check(url, "No brand impersonation")["passed"]


def test_too_many_subdomains():
    assert not check("https://a.b.c.d.example.com", "Reasonable number of subdomains")["passed"]
    assert check("https://www.shop.example.com", "Reasonable number of subdomains")["passed"]
    # two-part endings are understood: shop.example.co.uk has 1 subdomain, not 2
    assert check("https://a.shop.example.co.uk", "Reasonable number of subdomains")["passed"]


def test_suspicious_words_tld_hyphens_port():
    assert not check("https://secure-login.example.com", "No suspicious words in the domain")["passed"]
    assert not check("https://example.top", "Common domain ending")["passed"]
    assert not check("https://a-b-c-d.example.com", "Few hyphens in the domain")["passed"]
    assert not check("https://example.com:8080", "Standard port")["passed"]
    assert check("https://example.com:443", "Standard port")["passed"]


def test_url_shape_checks():
    assert not check("https://example.com/" + "a" * 150, "Normal URL shape")["passed"]
    assert not check("https://example.com/%61%62%63%64", "Normal URL shape")["passed"]
    assert not check("https://example.com/login/verify", "Normal URL shape")["passed"]
    assert check("https://example.com/login", "Normal URL shape")["passed"]


def test_embedded_redirect_url():
    assert not check("https://example.com/r?u=http://evil.example", "No second URL inside the link")["passed"]
    assert not check("https://example.com/r?u=https%3A%2F%2Fevil.example", "No second URL inside the link")["passed"]


def test_multiple_signals_add_up_and_cap_at_100():
    r = analyze_url("http://192.168.0.1:8080/secure/login/verify/%61%62%63%64/?u=http://x.example")
    assert r["risk"] == "High" and 45 <= r["score"] <= 100


def test_risk_thresholds():
    assert analyze_url("https://example.top")["score"] == 10
    assert risk("https://example.top") == "Low"
    assert risk("https://bit.ly/x") == "Medium"


# ---- privacy and safety --------------------------------------------------------------

def test_display_url_removes_userinfo_query_and_fragment():
    r = analyze_url("https://user:secret@example.com:8443/path?token=abc123#frag")
    assert r["display_url"] == "https://example.com:8443/path"
    assert "secret" not in r["display_url"] and "abc123" not in r["display_url"]


def test_analysis_never_touches_the_network(monkeypatch):
    def blocked(*a, **k):
        raise AssertionError("network access attempted")

    monkeypatch.setattr(socket, "socket", blocked)
    monkeypatch.setattr(socket, "getaddrinfo", blocked)
    monkeypatch.setattr(socket, "gethostbyname", blocked)
    assert analyze_url("https://www.example.com")["risk"] == "Low"
    assert analyze_url("http://192.168.1.1")["risk"] == "High"


def test_html_in_url_is_treated_as_plain_text():
    r = analyze_url("https://example.com/<script>alert(1)</script>")
    assert r["risk"] in ("Low", "Medium", "High")  # analyzed like any text, nothing executed
    assert isinstance(r["display_url"], str)
