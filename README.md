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

## Roadmap

- [x] Passo 1: escopo, stack e esqueleto com Docker Compose
- [ ] Passo 2: coletores (Steam, skins, notícias)
- [ ] Passo 3: feed com filtros e alertas de preço
- [ ] Passo 4: CI no GitHub Actions e Terraform opcional
