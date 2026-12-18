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

    # Agenda do time pelo football-data.org (sem token, a agenda de futebol fica desligada)
    football_data_token: str = ""
    # ID do time no football-data.org; vazio = procura FAVORITE_TEAM na competição abaixo
    football_data_team_id: str = ""
    football_data_competition: str = "BSA"

    # Times de CS em destaque: notícias que citam algum deles ganham a categoria "cs-br"
    cs_teams: str = "FURIA,MIBR,paiN,Imperial,Fluxo,ODDIK,Legacy,RED Canids,Sharks"

    @property
    def cs_team_list(self) -> list[str]:
        return _csv(self.cs_teams)

    @property
    def steam_genre_list(self) -> list[str]:
        return _csv(self.steam_genres)


settings = Settings()
