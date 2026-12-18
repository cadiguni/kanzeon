# kanzeon

[![CI](https://github.com/cadiguni/kanzeon/actions/workflows/ci.yml/badge.svg)](https://github.com/cadiguni/kanzeon/actions/workflows/ci.yml)

Agregador pessoal que fica de olho no que me interessa: ofertas da Steam por gênero, facas de CS2 com preço baixo e notícias de futebol, UFC, F1, CS e DevOps, com uma aba só para o meu time. Avisa quando um item cai abaixo do preço que eu defini.

![Tela do kanzeon](docs/screenshot.png)

## Destaques

- **Coleta periódica** de 3 tipos de fonte: API da loja Steam, API pública do Skinport e feeds RSS (incluindo Google News para o time do coração).
- **Alertas de preço** que disparam uma vez por item, direto pela tela.
- **Tudo em Docker Compose**: um comando sobe banco, API, worker e front.
- **CI no GitHub Actions**: testes com Postgres real, build do front, build das imagens e validação do Terraform.
- **Infra como código** opcional para Azure Container Apps, pronta para aplicar quando houver uma assinatura.

## Stack

| Camada | Tecnologia |
|---|---|
| API e worker | Python 3.13, FastAPI, SQLAlchemy 2, APScheduler, httpx |
| Banco | PostgreSQL 17 |
| Front | React 19, Vite |
| Infra | Docker Compose, GitHub Actions, Terraform (azurerm) |

## Arquitetura

```mermaid
flowchart LR
    subgraph Fontes
        S[Loja Steam]
        K[Skinport]
        R[Feeds RSS e Google News]
    end
    S & K & R --> W[worker<br/>coleta a cada 30 min]
    W --> DB[(PostgreSQL)]
    W -->|confere alertas| DB
    DB --> API[API FastAPI]
    API --> WEB[Front React]
```

| Serviço | Pasta | Papel |
|---|---|---|
| `db` | - | PostgreSQL 17 |
| `api` | `backend/` | FastAPI: `/items`, `/events`, `/categories`, `/alerts`, `/settings`, `/health` |
| `worker` | `backend/` | Roda os coletores e confere os alertas a cada `COLLECT_INTERVAL_MINUTES` |
| `web` | `frontend/` | Feed com abas, filtros e painel de alertas |

## Rodando

Precisa só de Docker.

```bash
cp .env.example .env
docker compose up --build
```

- Front: http://localhost:5173
- API: http://localhost:8000 (documentação interativa em http://localhost:8000/docs)

Depois de um `git pull`, rode `docker compose up --build` de novo para as imagens pegarem o código novo.

**Desenvolvendo?** Use o modo dev, que monta o código da sua máquina nos containers e recarrega a cada alteração:

```bash
docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
```

## Configuração

No `.env`:

| Variável | Para quê | Padrão |
|---|---|---|
| `FAVORITE_TEAM` | Time com aba própria de notícias; vazio desliga | `Grêmio` |
| `CS_TEAMS` | Times de CS em destaque nas notícias da HLTV (categoria `cs-br`) | `FURIA,MIBR,paiN,...` |
| `STEAM_GENRES` | Gêneros da Steam (em inglês) que entram no feed; vazio = todos | `RPG,Strategy,Action,Indie,Simulation` |
| `SKIN_MAX_PRICE` | Só mostra facas com preço mínimo até esse valor | `800` |
| `SKIN_CURRENCY` | Moeda dos preços de skins | `BRL` |
| `COLLECT_INTERVAL_MINUTES` | Intervalo entre coletas de ofertas e notícias | `30` |
| `AGENDA_INTERVAL_HOURS` | Intervalo entre coletas da agenda | `12` |
| `CORS_ORIGINS` | Endereços do front que podem chamar a API | `http://localhost:5173` |

Os feeds de notícias ficam em `backend/app/collectors/news.py` (`FEEDS`).

## Agenda

A aba **Agenda** (ou `http://localhost:5173/#agenda`) mostra os próximos 30 dias agrupados por dia, no fuso do navegador. Fontes:

- **F1**: classificação, sprint e corrida pela API gratuita da [Jolpica](https://github.com/jolpica/jolpica-f1), sem chave.
- **Futebol**: jogos do `FAVORITE_TEAM` em todas as competições do seu plano no [football-data.org](https://www.football-data.org). Precisa de `FOOTBALL_DATA_TOKEN`; o time é encontrado pelo nome na competição `FOOTBALL_DATA_COMPETITION` (padrão `BSA`, o Brasileirão) ou direto por `FOOTBALL_DATA_TEAM_ID`. Se o plano grátis bloquear os jogos do time (403), o coletor usa os jogos dessa competição e filtra o seu time.
- **CS**: próximas partidas dos times de `CS_TEAMS` pela [PandaScore](https://developers.pandascore.co) (plano grátis, `PANDASCORE_TOKEN`). O link abre a transmissão, de preferência em português.
- **UFC**: próximos eventos pela [UFCalendar](https://www.ufcalendar.com) (`UFCALENDAR_API_KEY`), no horário do card principal. Como o plano grátis tem 100 chamadas por mês, o worker não chama de novo antes de `AGENDA_INTERVAL_HOURS`, nem quando é reiniciado.

## Alertas de preço

Clique em **Alertas** e crie um alerta com um termo (ex: `karambit`), um preço máximo e a fonte. Depois de cada coleta, o worker procura itens com todas as palavras do termo no título e preço até o limite. Cada item dispara uma vez por alerta, e o número de alertas novos aparece no botão.

Ofertas e preços que não aparecem numa coleta há mais de 1 dia saem do feed e não disparam alertas.

## Notificações no Telegram e no Discord

O worker manda uma mensagem quando um alerta de preço dispara e `EVENT_REMINDER_MINUTES` antes de cada compromisso da agenda. Cada aviso sai uma vez só, e se todos os canais falharem ele é tentado de novo na próxima rodada.

**Telegram**
1. No Telegram, fale com o [@BotFather](https://t.me/BotFather), mande `/newbot` e copie o token para `TELEGRAM_BOT_TOKEN`.
2. Mande qualquer mensagem para o seu bot novo.
3. Abra `https://api.telegram.org/bot<TOKEN>/getUpdates` no navegador e copie o `chat.id` para `TELEGRAM_CHAT_ID`.

**Discord**
1. No canal, vá em Editar canal > Integrações > Webhooks > Novo webhook.
2. Copie a URL para `DISCORD_WEBHOOK_URL`.

Depois de reiniciar (`docker compose up -d`), use o botão **Testar notificação** no painel de Alertas ou `curl -X POST localhost:8000/notifications/test`.

## Histórico de preços

Cada oferta da Steam e cada faca guarda um ponto sempre que o preço muda. No feed, clique em **histórico** para ver o gráfico em degraus, com o preço atual, o mínimo, um tooltip ao passar o mouse e a tabela com todos os pontos (`GET /items/{id}/history`).

## Testes

```bash
cd backend
pip install -r requirements-dev.txt
pytest   # sem banco, os testes de API são pulados

# com o Postgres do compose rodando:
TEST_DATABASE_URL=postgresql+psycopg://kanzeon:kanzeon@localhost:5432/kanzeon pytest
```

O CI roda tudo isso a cada push e PR (`.github/workflows/ci.yml`).

## Deploy no Azure (opcional)

`infra/azure/` tem o Terraform para subir o projeto em Azure Container Apps, com Azure Container Registry, PostgreSQL Flexible Server e Log Analytics. Nada é aplicado automaticamente: o CI só roda `fmt` e `validate`. Os passos e o custo estimado estão em [infra/azure/README.md](infra/azure/README.md).

## Roadmap

- [x] Esqueleto com Docker Compose
- [x] Coletores (Steam, skins, notícias)
- [x] Feed com filtros e alertas de preço
- [x] Aba do time do coração
- [x] CI, README e Terraform opcional
- [x] Notificações no Telegram e no Discord
- [x] Histórico de preço com gráfico
