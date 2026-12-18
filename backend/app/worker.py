"""Worker que roda os coletores periodicamente."""

import logging
from datetime import datetime, timedelta, timezone

import httpx
from apscheduler.schedulers.blocking import BlockingScheduler
from sqlalchemy import func, select

from app.alerts import check_alerts
from app.collectors import news, skins, steam
from app.collectors.agenda import cs, f1, futebol, ufc
from app.config import settings
from app.db import Event, SessionLocal, init_db
from app.notify import notify_alert_hits, notify_upcoming_events
from app.store import save, save_events

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
log = logging.getLogger("worker")

COLLECTORS = {"steam": steam.collect, "skins": skins.collect, "news": news.collect}
AGENDA_COLLECTORS = {"f1": f1.collect, "futebol": futebol.collect, "cs": cs.collect, "ufc": ufc.collect}
# Fontes com cota mensal pequena: não chama de novo antes do intervalo, nem quando o worker reinicia
QUOTA_LIMITED = {"ufc"}
HEADERS = {"User-Agent": "kanzeon/0.1 (projeto pessoal)"}


def _client() -> httpx.Client:
    return httpx.Client(timeout=20, headers=HEADERS, follow_redirects=True)


def collect_all() -> None:
    with _client() as client:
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
    with _client() as client, SessionLocal.begin() as session:
        sent = notify_alert_hits(session, client)
    if sent:
        log.info("%d alertas enviados", sent)


def remind_events() -> None:
    with _client() as client, SessionLocal.begin() as session:
        sent = notify_upcoming_events(session, client)
    if sent:
        log.info("%d lembretes de agenda enviados", sent)


def _collected_recently(sport: str) -> bool:
    with SessionLocal() as session:
        last = session.scalar(select(func.max(Event.collected_at)).where(Event.sport == sport))
    limit = timedelta(hours=settings.agenda_interval_hours) * 0.9
    return last is not None and datetime.now(timezone.utc) - last < limit


def collect_agenda() -> None:
    with _client() as client:
        for name, collect in AGENDA_COLLECTORS.items():
            if name in QUOTA_LIMITED and _collected_recently(name):
                log.info("agenda %s: coletada há pouco, pulando para poupar a cota", name)
                continue
            try:
                saved = save_events(collect(client))
                log.info("agenda %s: %d compromissos salvos", name, saved)
            except Exception:
                log.exception("Agenda %s falhou", name)


def main() -> None:
    init_db()
    collect_all()
    collect_agenda()
    scheduler = BlockingScheduler()
    scheduler.add_job(collect_all, "interval", minutes=settings.collect_interval_minutes)
    scheduler.add_job(collect_agenda, "interval", hours=settings.agenda_interval_hours)
    scheduler.add_job(remind_events, "interval", minutes=5)
    log.info("Worker agendado a cada %s min", settings.collect_interval_minutes)
    scheduler.start()


if __name__ == "__main__":
    main()
