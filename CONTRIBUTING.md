# Contribuindo com o DEXX Hunt

Obrigado pelo interesse! As contribuições mais valiosas são **novos sites
no catálogo** e **correções de classificação** (site que mudou o
comportamento e passou a gerar falso positivo/negativo).

## Adicionar um site

Edite `dexx_hunt/sites.py` e adicione uma linha `Site(...)` na categoria
certa. O site precisa cumprir os três critérios:

1. **Perfil público sem login** — a página abre para qualquer visitante.
2. **Resposta que diferencia** — perfil existente e inexistente geram
   respostas distinguíveis (ex.: `200` x `404`). Se o site responde `200`
   para tudo, informe o `not_found_text`: o texto exato da página de
   "perfil não existe".
3. **Você testou os dois casos** — um username que existe e um que
   certamente não existe, e conferiu o resultado da ferramenta.

Nada de site que exija login, burle paywall ou exponha dado privado.
O DEXX Hunt é OSINT em fonte pública — esse é o limite do projeto.

## Antes de abrir o PR

```bash
pytest
python -m dexx_hunt --list-sites
```

Descreva no PR: o site adicionado, a categoria e como você testou os
dois casos (existente/inexistente).
