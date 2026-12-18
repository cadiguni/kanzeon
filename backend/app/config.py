from pydantic_settings import BaseSettings


def _csv(value: str) -> list[str]:
    return [v.strip() for v in value.split(",") if v.strip()]


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://kanzeon:kanzeon@localhost:5432/kanzeon"
    collect_interval_minutes: int = 30
    # Agenda muda pouco e algumas APIs têm cota mensal: coleta a cada N horas
    agenda_interval_hours: int = 12
    # Endereços do front que podem chamar a API, separados por vírgula
    cors_origins: str = "http://localhost:5173"

    # Steam: gêneros em inglês, como a loja devolve (vazio = todos)
    steam_genres: str = "RPG,Strategy,Action,Indie,Simulation"
    steam_country: str = "br"

    # Skins de CS: só facas com preço mínimo até esse valor
    skin_currency: str = "BRL"
    skin_max_price: float = 800.0

    # Time do coração: ganha uma aba própria com notícias só dele (vazio = desliga)
    favorite_team: str = "Grêmio"

    # Notificações (deixe vazio para desligar cada canal)
    telegram_bot_token: str = ""
    telegram_chat_id: str = ""
    discord_webhook_url: str = ""
    # Avisa N minutos antes de cada compromisso da agenda (0 desliga)
    event_reminder_minutes: int = 30
    # Fuso usado nos horários das mensagens
    timezone: str = "America/Sao_Paulo"

    # Agenda do time pelo football-data.org (sem token, a agenda de futebol fica desligada)
    football_data_token: str = ""
    # ID do time no football-data.org; vazio = procura FAVORITE_TEAM na competição abaixo
    football_data_team_id: str = ""
    football_data_competition: str = "BSA"

    # Agenda de CS (partidas dos times de CS_TEAMS) e de UFC; sem chave, cada uma fica desligada
    pandascore_token: str = ""
    ufcalendar_api_key: str = ""

    # Times de CS em destaque: notícias que citam algum deles ganham a categoria "cs-br"
    cs_teams: str = "FURIA,MIBR,paiN,Imperial,Fluxo,ODDIK,Legacy,RED Canids,Sharks"

    @property
    def cs_team_list(self) -> list[str]:
        return _csv(self.cs_teams)

    @property
    def steam_genre_list(self) -> list[str]:
        return _csv(self.steam_genres)


settings = Settings()
