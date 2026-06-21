from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, status

from app.models.profile import ProfileCredentials, ProfileSession
from app.services.db_service import DBService, ProfileAlreadyExistsError

router = APIRouter(prefix="/profiles", tags=["profiles"])


def get_db_service(request: Request) -> DBService:
    return request.app.state.db_service


DBServiceDependency = Annotated[DBService, Depends(get_db_service)]


@router.post("", response_model=ProfileSession, status_code=status.HTTP_201_CREATED)
def create_profile(
    credentials: ProfileCredentials,
    db_service: DBServiceDependency,
) -> ProfileSession:
    try:
        return db_service.create_profile(credentials.display_name, credentials.password)
    except ProfileAlreadyExistsError as error:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error


@router.post("/login", response_model=ProfileSession)
def login_profile(
    credentials: ProfileCredentials,
    db_service: DBServiceDependency,
) -> ProfileSession:
    session = db_service.authenticate_profile(credentials.display_name, credentials.password)

    if session is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid name or password.",
        )

    return session
