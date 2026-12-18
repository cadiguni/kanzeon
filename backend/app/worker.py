"""Worker que roda os coletores periodicamente."""

import logging

import httpx
from apscheduler.schedulers.blocking import BlockingScheduler

from app.alerts import check_alerts
from app.collectors import news, skins, steam
from app.config import settings
from app.db import SessionLocal, init_db
from app.store import save

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("worker")

COLLECTORS = {"steam": steam.collect, "skins": skins.collect, "news": news.collect}
HEADERS = {"User-Agent": "kanzeon/0.1 (projeto pessoal)"}


def collect_all() -> None:
    with httpx.Client(timeout=20, headers=HEADERS, follow_redirects=True) as client:
        for name, collect in COLLECTORS.items():
            try:
                saved = save(collect(client))
                log.info("%s: %d itens salvos", name, saved)
            except Exception:
                # Uma fonte fora do ar não pode derrubar as outras
                log.exception("Coletor %s falhou", name)
    with SessionLocal.begin() as session:
        hits = check_alerts(session)
    if hits:
        log.info("%d novos alertas de preço", hits)


def main() -> None:
    init_db()
    collect_all()
    scheduler = BlockingScheduler()
    scheduler.add_job(collect_all, "interval", minutes=settings.collect_interval_minutes)
    log.info("Worker agendado a cada %s min", settings.collect_interval_minutes)
    scheduler.start()


if __name__ == "__main__":
    main()
