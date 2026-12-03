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
    assert "private" in check("http://10.0.0.5/", "Not a local or private address")["detail"]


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


# ---- alternative IP formats, local addresses (browser-style parsing) -------------------

LOOPBACK_FORMS = [
    "https://127.0.0.1", "https://0177.0.0.1", "https://0x7f.0.0.1", "https://2130706433",
    "https://0x7f000001", "https://127.1", "https://017700000001", "https://[::1]/",
    "https://[::ffff:127.0.0.1]/", "https://0.0.0.0/",
]


@pytest.mark.parametrize("url", LOOPBACK_FORMS)
def test_every_loopback_form_is_high_and_local(url):
    assert not check(url, "Domain name (not an IP address)")["passed"]
    assert not check(url, "Not a local or private address")["passed"]
    assert risk(url) == "High"


@pytest.mark.parametrize("url", ["https://0177.0.0.1", "https://0x7f.0.0.1", "https://2130706433", "https://127.1"])
def test_disguised_forms_explain_the_real_address(url):
    detail = check(url, "Domain name (not an IP address)")["detail"]
    assert "disguised" in detail and "127.0.0.1" in detail


def test_plain_ip_is_not_called_disguised():
    assert "disguised" not in check("https://127.0.0.1", "Domain name (not an IP address)")["detail"]


@pytest.mark.parametrize("url", [
    "http://192.168.1.1/login", "https://10.0.0.5", "https://172.16.0.1", "https://169.254.1.1",
    "https://0300.0250.0.1",  # octal for 192.168.0.1
    "https://3232235777",     # decimal for 192.168.1.1
])
def test_private_addresses_are_never_safe_domains(url):
    assert not check(url, "Not a local or private address")["passed"]
    assert risk(url) in ("Medium", "High")


def test_public_ip_is_flagged_as_ip_but_not_as_local():
    assert not check("https://8.8.8.8", "Domain name (not an IP address)")["passed"]
    assert check("https://8.8.8.8", "Not a local or private address")["passed"]
    assert risk("https://8.8.8.8") != "Low"


@pytest.mark.parametrize("url", [
    "https://localhost", "https://LOCALHOST", "https://localhost.", "https://localhost:8443/admin",
    "https://app.localhost", "https://printer.local", "https://nas.lan", "https://router",
    "https://db.internal", "https://127.0.0.1.nip.io",
])
def test_local_host_names_are_warned_about(url):
    assert not check(url, "Not a local or private address")["passed"]
    assert risk(url) != "Low"


def test_ordinary_domains_are_not_called_local():
    for url in ["https://example.com", "https://www.example.co.uk", "https://evil.example", "https://123.example.com"]:
        assert check(url, "Not a local or private address")["passed"]
        assert check(url, "Domain name (not an IP address)")["passed"]


@pytest.mark.parametrize("url", ["https://1.2.3.4.5", "https://999.1.1.1", "https://256.0.0.1", "https://08.0.0.1",
                                 "https://0xzz.1", "https://4294967296"])
def test_malformed_numeric_hosts_are_rejected_not_crashing(url):
    with pytest.raises(UrlAnalysisError):
        analyze_url(url)


def test_low_is_never_the_result_for_a_numeric_or_local_address():
    for url in LOOPBACK_FORMS + ["https://localhost", "https://8.8.8.8", "https://router"]:
        assert risk(url) != "Low"


# ---- brand impersonation -----------------------------------------------------------------

def test_exact_brand_on_unverified_ending_is_flagged_with_careful_wording():
    c = check("https://paypal.xyz", "No brand impersonation")
    assert not c["passed"] and "Unverified brand-like domain" in c["detail"]
    assert "paypal.com" in c["detail"]  # points to the known site
    assert risk("https://paypal.xyz") in ("Medium", "High")


@pytest.mark.parametrize("url", ["https://paypal.net", "https://google.example", "https://apple.xyz"])
def test_exact_brand_name_on_other_endings_is_not_silently_trusted(url):
    assert not check(url, "No brand impersonation")["passed"]
    assert risk(url) != "Low"


@pytest.mark.parametrize("url", ["https://paypa1-login.example", "https://secure-paypal-example.com"])
def test_lookalike_and_embedded_brand_are_high(url):
    c = check(url, "No brand impersonation")
    assert not c["passed"] and "Unverified brand-like domain" in c["detail"]
    assert risk(url) == "High"


def test_brand_in_userinfo_is_high_and_judged_by_the_real_host():
    r = analyze_url("https://paypal.com@evil.example")
    assert r["risk"] == "High"
    at = next(c for c in r["checks"] if c["name"] == "No hidden '@' trick")
    assert not at["passed"] and "evil.example" in at["detail"]
    assert "paypal.com" not in r["display_url"]


@pytest.mark.parametrize("url", [
    "https://paypal.com", "https://www.paypal.com/signin", "https://www.google.de/", "https://www.amazon.co.uk/",
    "https://www.amazon.de", "https://www.apple.com.cn/", "https://www.google.co.jp/", "https://example.com",
    "https://appleseed-farm.example", "https://pineapple.com",
])
def test_legitimate_sites_are_not_false_positives(url):
    assert check(url, "No brand impersonation")["passed"]
    assert risk(url) == "Low"


def test_regional_and_official_domains_are_low():
    for url in ["https://paypal.com", "https://www.google.de/", "https://www.amazon.co.uk/"]:
        assert analyze_url(url)["score"] == 0
