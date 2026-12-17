# Escopo do MVP

## Fontes

| Fonte | O que coleta | Como (plano) |
|---|---|---|
| Steam | Ofertas filtradas por gênero (ex: RPG, estratégia, roguelike) | API pública da loja (`store.steampowered.com/api/featuredcategories` e busca por `specials`), sem chave |
| Skins de CS | Preços de skins, foco em facas abaixo de um preço alvo | API pública do Skinport (`/v1/items`) e preço do Steam Community Market |
| Notícias | Futebol, UFC/lutas, F1, DevOps | Feeds RSS (uma lista configurável por tema) |

## Funcionalidades do MVP

1. Worker coleta cada fonte a cada N minutos e salva no Postgres.
2. API (FastAPI) lista itens com filtro por fonte e categoria.
3. Front (React) mostra um feed com filtros por tema.
4. Alerta quando uma faca ou jogo cair abaixo do preço definido.

## Fora do MVP

- Deploy em nuvem (Terraform para Azure/AWS fica opcional, sem aplicar).
- Anotador estilo Notion: próximo MVP.

## Stack

Python 3.13 + FastAPI + SQLAlchemy, Postgres 17, React 19 + Vite, tudo em Docker Compose.
