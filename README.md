# DEXX Hunt 🎯

**Onde esse username tem perfil público?**

O DEXX Hunt verifica, em segundos, em quais de **773 sites públicos** um
username tem uma página de perfil — desenvolvimento, segurança/CTF,
redes sociais, design, foto, vídeo e jogos.

É uma ferramenta de **OSINT em fontes públicas**: ela só consulta páginas
de perfil que qualquer pessoa consegue abrir no navegador. Nada de login,
nada de dado privado, nada de invasão.

> ⚠️ **Uso legal e autorizado.** Use no seu próprio username (auditoria da
> sua pegada digital), em pesquisa de segurança ou em investigação
> autorizada. Perfil encontrado **não** prova que é a mesma pessoa —
> usernames iguais podem pertencer a pessoas diferentes. Cruze foto, bio
> e contexto antes de concluir qualquer coisa. Perseguir, expor ou
> assediar alguém não é OSINT: é crime.

## Por que ele é honesto

A maioria dos "username checkers" chuta: ou diz que achou, ou que não
achou. O DEXX Hunt trabalha com **três estados**:

| Resultado | Significado |
|---|---|
| `[+] encontrado` | A página pública do perfil respondeu como existente |
| `[-] não encontrado` | O site respondeu que o perfil não existe |
| `[?] inconclusivo` | Bloqueio, login wall, rate-limit ou erro de rede — a ferramenta admite que não sabe |

Isso importa: um `[?]` no Instagram ou no X não é um "não". É um "o site
não deixou verificar", e você decide o próximo passo com essa informação
na mão, não com um falso negativo.

## Instalação

Requer **Python 3.10+**. Sem dependências externas — só a biblioteca padrão.

```bash
git clone https://github.com/danielworktechbr-bot/dexx-hunt.git
cd dexx-hunt
pip install .
```

Ou rode direto do código, sem instalar:

```bash
python -m dexx_hunt seu_username
```

## Uso

```bash
# Verificação completa
dexx-hunt seu_username

# Só os perfis encontrados
dexx-hunt seu_username --only-found

# Só uma categoria: blog | business | creative | dev | finance | gaming | health | hobby | misc | news | security | shopping | social
dexx-hunt seu_username --category security

# Saída em JSON, para scripts e relatórios
dexx-hunt seu_username --json > resultado.json

# Listar os 773 sites do catálogo
dexx-hunt --list-sites
```

Saída de exemplo (ilustrativa):

```text
Verificando @seu_username em 773 sites públicos...

[+] GitHub             https://github.com/seu_username
[+] TryHackMe          https://tryhackme.com/p/seu_username
[-] GitLab             https://gitlab.com/seu_username
[?] Instagram          https://www.instagram.com/seu_username/  (HTTP 403 (bloqueio/login/rate-limit))
...

Resumo: 12 encontrado(s), 35 não encontrado(s), 4 inconclusivo(s) de 773 sites.
```

## Como funciona

1. O username é validado antes de qualquer requisição (letras, números,
   `.`, `-`, `_`) — nada de URL quebrada ou injeção de caminho.
2. As páginas públicas de perfil são consultadas em paralelo
   (`--workers`, padrão 16) com timeout por site (`--timeout`, padrão 10s).
3. Cada resposta é classificada: `200` = encontrado, `404/410` = não
   encontrado, `401/403/429/5xx`, redirect para login ou erro de rede =
   inconclusivo. Sites que respondem `200` para tudo (ex.: Hacker News)
   têm marcador de texto "perfil não existe" no catálogo.
4. O resultado sai na ordem do catálogo, estável para comparar execuções.

## Limitações (leia antes de confiar)

- **Falso positivo é possível:** alguns sites respondem `200` com página
  genérica. Confira o perfil aberto antes de registrar como achado.
- **Falso negativo também:** perfil existe mas o site bloqueou a consulta
  (`[?]`), ou o username usa formato diferente naquela plataforma.
- **Mesmo username ≠ mesma pessoa.** O DEXX Hunt acha *onde* o nome
  existe; *de quem* é, só a sua análise diz.

## Desenvolvimento

```bash
pip install pytest
pytest
```

Os testes não usam rede: o motor recebe um "abridor de URL" injetável e
os testes simulam as respostas HTTP.

Quer adicionar um site ao catálogo? Veja [CONTRIBUTING.md](CONTRIBUTING.md).
Critério básico: página de perfil pública, sem login, e resposta que
diferencie perfil existente de inexistente.

## Roadmap

- [ ] Verificação periódica do catálogo (sites mudam de URL e de comportamento)
- [ ] Exportação em CSV/HTML para relatório de investigação
- [ ] Verificação de e-mail em serviços públicos (com o mesmo rigor de uso legal)
- [ ] Modo de auditoria pessoal: compara execuções e avisa perfil novo com seu username

## Autor

Feito por **Denner** — [@dexx.offsec](https://www.instagram.com/dexx.offsec/)
no Instagram: segurança ofensiva, OSINT, eletrônica e automação na prática.

## Licença

[MIT](LICENSE) — use, modifique e compartilhe, mantendo o aviso de copyright.

## Fontes do catálogo

Os 773 padrões de URL foram compilados a partir de listas públicas —
nenhum código de terceiros foi copiado:

- [WhatsMyName](https://github.com/WebBreacher/WhatsMyName), de Micah
  Hoffman e contribuidores, dados sob CC BY-SA 4.0 (categorias NSFW e
  arquivadas excluídas);
- [Sherlock Project](https://github.com/sherlock-project/sherlock),
  dados sob licença MIT.

O código do DEXX Hunt é MIT (ver `LICENSE`); os dados derivados do
WhatsMyName seguem a atribuição CC BY-SA 4.0 acima.
