"""Testes do motor de verificação — sem rede, com opener falso."""

import pytest

from dexx_hunt.checker import (
    Status,
    check_site,
    check_username,
    classify,
    validate_username,
)
from dexx_hunt.sites import SITES, Site

GITHUB = Site("GitHub", "https://github.com/{username}", "dev")
HN = Site(
    "Hacker News",
    "https://news.ycombinator.com/user?id={username}",
    "dev",
    not_found_text="No such user",
)


def opener_returning(status, body="", final_url=None):
    def _opener(url, timeout):
        return status, final_url or url, body

    return _opener


# --- validação de username -------------------------------------------------

@pytest.mark.parametrize("ok", ["dexx", "dexx.offsec", "a-b_c.1", "@dexx"])
def test_validate_username_accepts_common_formats(ok):
    assert validate_username(ok) == ok.lstrip("@")


@pytest.mark.parametrize(
    "bad", ["", "com espaço", "a/b", "../etc", "a..b", "-comeca-com-hifen", "x" * 65]
)
def test_validate_username_rejects_unsafe(bad):
    with pytest.raises(ValueError):
        validate_username(bad)


# --- classificação ----------------------------------------------------------

def test_classify_200_is_found():
    status, _ = classify(GITHUB, 200, "https://github.com/dexx", "<html>")
    assert status is Status.FOUND


def test_classify_404_is_not_found():
    status, _ = classify(GITHUB, 404, "https://github.com/ninguem", "")
    assert status is Status.NOT_FOUND


@pytest.mark.parametrize("code", [401, 403, 429, 500, 503])
def test_classify_block_or_server_error_is_unknown(code):
    status, _ = classify(GITHUB, code, "https://github.com/dexx", "")
    assert status is Status.UNKNOWN


def test_classify_200_with_not_found_marker():
    status, _ = classify(HN, 200, HN.url_for("ninguem"), "No such user.")
    assert status is Status.NOT_FOUND


def test_classify_login_redirect_is_unknown():
    status, _ = classify(
        GITHUB, 200, "https://github.com/login?return_to=/dexx", ""
    )
    assert status is Status.UNKNOWN


# --- check_site / check_username --------------------------------------------

def test_check_site_found():
    result = check_site(GITHUB, "dexx", opener=opener_returning(200))
    assert result.status is Status.FOUND
    assert result.url == "https://github.com/dexx"
    assert result.to_dict()["status"] == "found"


def test_check_site_network_error_is_unknown_not_crash():
    def boom(url, timeout):
        raise TimeoutError("sem rede")

    result = check_site(GITHUB, "dexx", opener=boom)
    assert result.status is Status.UNKNOWN
    assert result.http_status is None


def test_check_username_keeps_catalog_order():
    sites = [Site(f"S{i}", f"https://example.com/{i}/{{username}}", "dev")
             for i in range(10)]
    results = check_username("dexx", sites, opener=opener_returning(404))
    assert [r.site for r in results] == [f"S{i}" for i in range(10)]
    assert all(r.status is Status.NOT_FOUND for r in results)


# --- catálogo ----------------------------------------------------------------

def test_catalog_is_well_formed():
    assert len(SITES) > 700
    names = [s.name for s in SITES]
    assert len(names) == len(set(names)), "nomes de site duplicados"
    for site in SITES:
        assert "{username}" in site.url_template
        assert site.url_template.startswith("https://")
        assert site.url_for("dexx").endswith(("dexx", "dexx/", "dexx.bsky.social")) \
            or "dexx" in site.url_for("dexx")


def test_catalog_urls_are_unique():
    templates = [s.url_template.lower() for s in SITES]
    assert len(templates) == len(set(templates)), "URLs de perfil duplicadas"


def test_catalog_has_security_category():
    assert any(s.category == "security" for s in SITES)


def test_classify_found_marker_confirms_profile():
    site = Site("Exemplo", "https://example.com/{username}", "misc",
                found_text="perfil-verificado")
    status, _ = classify(site, 200, site.url_for("dexx"),
                         "<div class=perfil-verificado>")
    assert status is Status.FOUND


def test_classify_200_without_found_marker_is_unknown():
    site = Site("Exemplo", "https://example.com/{username}", "misc",
                found_text="perfil-verificado")
    status, _ = classify(site, 200, site.url_for("ninguem"), "<html>oi")
    assert status is Status.UNKNOWN
