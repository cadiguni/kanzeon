# radar

Agregador pessoal que fica de olho em ofertas da Steam, preços de skins de CS (principalmente facas) e notícias de futebol, UFC, F1 e DevOps.

## Rodando

Precisa só de Docker.

```bash
cp .env.example .env
docker compose up --build
```

- Front: http://localhost:5173
- API: http://localhost:8000 (docs em http://localhost:8000/docs)

## Arquitetura

```
worker (coletores) ──> Postgres <── API (FastAPI) <── front (React)
```

| Serviço | Pasta | Papel |
|---|---|---|
| `db` | - | Postgres 17 |
| `api` | `backend/` | FastAPI, expõe `/items` e `/health` |
| `worker` | `backend/` | Roda os coletores a cada `COLLECT_INTERVAL_MINUTES` |
| `web` | `frontend/` | Feed com filtros |

Escopo detalhado em [docs/SCOPE.md](docs/SCOPE.md).

## Configurando as fontes

No `.env`:

| Variável | Para quê | Padrão |
|---|---|---|
| `STEAM_GENRES` | Gêneros da Steam (em inglês) que entram no feed; vazio = todos | `RPG,Strategy,Action,Indie,Simulation` |
| `SKIN_MAX_PRICE` | Só mostra facas com preço mínimo até esse valor | `800` |
| `SKIN_CURRENCY` | Moeda dos preços de skins | `BRL` |
| `COLLECT_INTERVAL_MINUTES` | Intervalo entre coletas | `30` |

Os feeds de notícias ficam em `backend/app/collectors/news.py` (`FEEDS`).

## Alertas de preço

Clique em **Alertas** no topo da tela e crie um alerta com um termo (ex: `karambit`), um preço máximo e a fonte. Depois de cada coleta, o worker procura itens com todas as palavras do termo no título e preço até o limite. Cada item dispara uma vez por alerta, e o número de alertas novos aparece no botão.

Ofertas e preços que não aparecem numa coleta há mais de 1 dia saem do feed e não disparam alertas.

## Testes

```bash
cd backend
pip install -r requirements-dev.txt
pytest                      # testes sem banco
TEST_DATABASE_URL=postgresql+psycopg://radar:radar@localhost:5432/radar pytest   # inclui API e alertas
```

## Roadmap

- [x] Passo 1: escopo, stack e esqueleto com Docker Compose
- [x] Passo 2: coletores (Steam, skins, notícias)
- [x] Passo 3: feed com filtros e alertas de preço
- [ ] Passo 4: CI no GitHub Actions e Terraform opcional
