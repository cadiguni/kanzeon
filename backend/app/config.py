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

    # Times de CS em destaque: notícias que citam algum deles ganham a categoria "cs-br"
    cs_teams: str = "FURIA,MIBR,paiN,Imperial,Fluxo,ODDIK,Legacy,RED Canids,Sharks"

    @property
    def cs_team_list(self) -> list[str]:
        return _csv(self.cs_teams)

    @property
    def steam_genre_list(self) -> list[str]:
        return _csv(self.steam_genres)


settings = Settings()
