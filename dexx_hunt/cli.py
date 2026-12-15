"""Interface de linha de comando do DEXX Hunt."""

from __future__ import annotations

import argparse
import json
import sys

from . import __version__
from .checker import Status, check_username, validate_username
from .sites import CATEGORIES, SITES, sites_by_category

BANNER = """\
╔══════════════════════════════════════════════════════════════╗
║  DEXX HUNT — onde esse username tem perfil público?          ║
║  Uso legal: seu próprio username ou investigação autorizada. ║
║  Perfil encontrado ≠ mesma pessoa. Confira antes de concluir.║
╚══════════════════════════════════════════════════════════════╝"""

SYMBOLS = {
    Status.FOUND: "[+]",
    Status.NOT_FOUND: "[-]",
    Status.UNKNOWN: "[?]",
}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="dexx-hunt",
        description=(
            "Verifica em quais sites públicos um username tem perfil. "
            "Somente fontes públicas; use no seu próprio username ou "
            "em investigação autorizada."
        ),
    )
    parser.add_argument("username", nargs="?", help="username a verificar")
    parser.add_argument(
        "--category",
        choices=CATEGORIES,
        help="verificar só uma categoria de sites",
    )
    parser.add_argument(
        "--only-found",
        action="store_true",
        help="mostrar só os perfis encontrados",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="saída em JSON (para scripts e relatórios)",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="timeout por site, em segundos (padrão: 10)",
    )
    parser.add_argument(
        "--workers",
        type=int,
        default=16,
        help="consultas simultâneas (padrão: 16)",
    )
    parser.add_argument(
        "--list-sites",
        action="store_true",
        help="listar os sites do catálogo e sair",
    )
    parser.add_argument(
        "--version", action="version", version=f"dexx-hunt {__version__}"
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.list_sites:
        for site in SITES:
            print(f"{site.category:10} {site.name:28} {site.url_template}")
        print(f"\nTotal: {len(SITES)} sites")
        return 0

    if not args.username:
        build_parser().print_usage(sys.stderr)
        print("erro: informe um username ou use --list-sites", file=sys.stderr)
        return 2

    try:
        username = validate_username(args.username)
    except ValueError as exc:
        print(f"erro: {exc}", file=sys.stderr)
        return 2

    sites = sites_by_category(args.category)
    results = check_username(
        username, sites, timeout=args.timeout, workers=args.workers
    )

    found = [r for r in results if r.status is Status.FOUND]
    unknown = [r for r in results if r.status is Status.UNKNOWN]

    if args.json:
        print(
            json.dumps(
                {
                    "username": username,
                    "checked": len(results),
                    "found": len(found),
                    "unknown": len(unknown),
                    "results": [r.to_dict() for r in results],
                },
                ensure_ascii=False,
                indent=2,
            )
        )
        return 0

    print(BANNER)
    print(f"\nVerificando @{username} em {len(sites)} sites públicos...\n")
    for result in results:
        if args.only_found and result.status is not Status.FOUND:
            continue
        print(
            f"{SYMBOLS[result.status]} {result.site:28} {result.url}"
            + (f"  ({result.detail})" if result.status is Status.UNKNOWN else "")
        )
    print(
        f"\nResumo: {len(found)} encontrado(s), "
        f"{len(results) - len(found) - len(unknown)} não encontrado(s), "
        f"{len(unknown)} inconclusivo(s) de {len(results)} sites."
    )
    print(
        "Lembrete: username igual não prova que é a mesma pessoa. "
        "Cruze foto, bio e contexto antes de concluir qualquer coisa."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
