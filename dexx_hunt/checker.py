"""Motor de verificação do DEXX Hunt.

Consulta apenas páginas públicas de perfil e classifica cada resultado
em três estados honestos:

- ``found``     — a página pública do perfil respondeu como existente;
- ``not_found`` — o site respondeu que o perfil não existe;
- ``unknown``   — bloqueio, login wall, rate-limit ou erro de rede:
  a ferramenta admite que não sabe, em vez de chutar.

Um resultado ``found`` NÃO prova que a conta pertence à mesma pessoa:
usernames iguais em sites diferentes podem ser de pessoas diferentes.
"""

from __future__ import annotations

import re
import ssl
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass
from enum import Enum
from typing import Callable, Iterable

from .sites import Site

USERNAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}$")

USER_AGENT = (
    "dexx-hunt/0.1.0 (OSINT username checker; "
    "public profiles only; +https://github.com/)"
)

# Limite de leitura do corpo: só precisamos do começo da página para
# detectar marcadores de "perfil não existe".
MAX_BODY_BYTES = 65_536


class Status(str, Enum):
    FOUND = "found"
    NOT_FOUND = "not_found"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class Result:
    site: str
    category: str
    url: str
    status: Status
    http_status: int | None = None
    detail: str = ""

    def to_dict(self) -> dict:
        return {
            "site": self.site,
            "category": self.category,
            "url": self.url,
            "status": self.status.value,
            "http_status": self.http_status,
            "detail": self.detail,
        }


def validate_username(username: str) -> str:
    """Valida o username antes de montar qualquer URL.

    Aceita letras, números, ponto, hífen e underscore — o denominador
    comum da maioria das plataformas — e rejeita qualquer coisa que
    possa quebrar a URL (barra, espaço, ``..`` etc.).
    """
    username = username.strip().lstrip("@")
    if not USERNAME_RE.match(username) or ".." in username:
        raise ValueError(
            f"username inválido: {username!r} "
            "(use letras, números, '.', '-' ou '_', até 64 caracteres)"
        )
    return username


# Assinatura do "abridor" de URL, injetável para testes sem rede:
# recebe (url, timeout) e devolve (http_status, url_final, corpo_texto).
Opener = Callable[[str, float], "tuple[int, str, str]"]


def default_opener(url: str, timeout: float) -> tuple[int, str, str]:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "text/html,*/*"},
        method="GET",
    )
    context = ssl.create_default_context()
    try:
        with urllib.request.urlopen(
            request, timeout=timeout, context=context
        ) as response:
            body = response.read(MAX_BODY_BYTES).decode(
                "utf-8", errors="ignore"
            )
            return response.status, response.geturl(), body
    except urllib.error.HTTPError as exc:
        # 404/403/429 etc. também são respostas válidas para classificar.
        try:
            body = exc.read(MAX_BODY_BYTES).decode("utf-8", errors="ignore")
        except Exception:
            body = ""
        return exc.code, exc.geturl() or url, body


def classify(
    site: Site, http_status: int, final_url: str, body: str
) -> tuple[Status, str]:
    """Traduz uma resposta HTTP em found / not_found / unknown."""
    if site.found_text and site.found_text in body and http_status < 400:
        return Status.FOUND, "marcador do perfil confirmado na página"
    if site.not_found_text and site.not_found_text in body:
        return Status.NOT_FOUND, "página diz que o perfil não existe"
    if http_status in (404, 410):
        return Status.NOT_FOUND, f"HTTP {http_status}"
    if http_status in (401, 403, 429):
        return Status.UNKNOWN, f"HTTP {http_status} (bloqueio/login/rate-limit)"
    if http_status >= 500:
        return Status.UNKNOWN, f"HTTP {http_status} (erro do servidor)"
    if http_status == 200:
        if site.found_text:
            return Status.UNKNOWN, "página respondeu, mas sem o marcador do perfil"
        lowered = final_url.lower()
        if "/login" in lowered or "/accounts/login" in lowered:
            return Status.UNKNOWN, "redirecionado para login"
        return Status.FOUND, "perfil público respondeu"
    return Status.UNKNOWN, f"HTTP {http_status}"


def check_site(
    site: Site,
    username: str,
    timeout: float = 10.0,
    opener: Opener = default_opener,
) -> Result:
    url = site.url_for(username)
    try:
        http_status, final_url, body = opener(url, timeout)
    except Exception as exc:  # rede, DNS, TLS, timeout...
        return Result(
            site=site.name,
            category=site.category,
            url=url,
            status=Status.UNKNOWN,
            http_status=None,
            detail=f"erro de rede: {exc.__class__.__name__}",
        )
    status, detail = classify(site, http_status, final_url, body)
    return Result(
        site=site.name,
        category=site.category,
        url=url,
        status=status,
        http_status=http_status,
        detail=detail,
    )


def check_username(
    username: str,
    sites: Iterable[Site],
    timeout: float = 10.0,
    workers: int = 16,
    opener: Opener = default_opener,
) -> list[Result]:
    """Verifica o username em todos os sites, em paralelo.

    Os resultados voltam na ordem do catálogo, não na ordem em que
    as respostas chegam — saída estável para comparar execuções.
    """
    username = validate_username(username)
    site_list = list(sites)
    results: dict[int, Result] = {}
    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {
            pool.submit(check_site, site, username, timeout, opener): i
            for i, site in enumerate(site_list)
        }
        for future in as_completed(futures):
            results[futures[future]] = future.result()
    return [results[i] for i in range(len(site_list))]
