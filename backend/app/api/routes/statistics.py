from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Header, HTTPException, Request, status

from app.models.statistics import (
    AgentKind,
    AgentStatisticsResponse,
    AgentStatisticsSummary,
)
from app.services.db_service import DBService

router = APIRouter(prefix="/statistics", tags=["statistics"])


def get_db_service(request: Request) -> DBService:
    return request.app.state.db_service


DBServiceDependency = Annotated[DBService, Depends(get_db_service)]


@router.get("/agents/{agent}", response_model=AgentStatisticsResponse)
def get_agent_statistics(
    agent: AgentKind,
    db_service: DBServiceDependency,
    from_date: date | None = None,
    to_date: date | None = None,
    profile_token: Annotated[str | None, Header(alias="X-Profile-Token")] = None,
) -> AgentStatisticsResponse:
    profile = db_service.get_profile_for_session(profile_token) if profile_token else None

    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Player login is required.",
        )

    games = db_service.list_agent_game_statistics(
        player_id=profile.id,
        agent=agent,
        from_date=from_date,
        to_date=to_date,
    )
    total_games = len(games)
    agent_wins = sum(
        game.winner is not None and game.winner is not game.human_color for game in games
    )
    human_wins = sum(game.winner is game.human_color for game in games)
    draws = sum(game.winner is None for game in games)
    average_moves = sum(game.total_moves for game in games) / total_games if games else 0
    average_duration = sum(game.duration_seconds for game in games) / total_games if games else 0

    return AgentStatisticsResponse(
        agent=agent,
        from_date=from_date,
        to_date=to_date,
        summary=AgentStatisticsSummary(
            total_games=total_games,
            agent_wins=agent_wins,
            human_wins=human_wins,
            draws=draws,
            average_moves=average_moves,
            average_duration_seconds=average_duration,
        ),
        games=games,
    )
