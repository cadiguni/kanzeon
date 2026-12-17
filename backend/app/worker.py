"""Worker que roda os coletores periodicamente.

Os coletores de verdade (Steam, skins e notícias) entram no passo 2.
"""

import logging

from apscheduler.schedulers.blocking import BlockingScheduler

from app.config import settings
from app.db import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("worker")


def collect_all() -> None:
    log.info("Coleta iniciada (coletores ainda não implementados)")


def main() -> None:
    init_db()
    collect_all()
    scheduler = BlockingScheduler()
    scheduler.add_job(collect_all, "interval", minutes=settings.collect_interval_minutes)
    log.info("Worker agendado a cada %s min", settings.collect_interval_minutes)
    scheduler.start()


if __name__ == "__main__":
    main()
