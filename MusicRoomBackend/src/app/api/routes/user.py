"""The signed-in user's own profile."""

from fastapi import APIRouter, status

from app.api.deps import CurrentUser, SessionDep
from app.schemas.user import UserDetail, UserUpdate

router = APIRouter(prefix="/users", tags=["users"])

_UNAUTHORIZED = {status.HTTP_401_UNAUTHORIZED: {"description": "Missing or invalid access token."}}


@router.get("/me", summary="Get my profile", responses=_UNAUTHORIZED)
async def get_me(user: CurrentUser) -> UserDetail:
    return UserDetail.model_validate(user)


@router.patch("/me", summary="Update my profile", responses=_UNAUTHORIZED)
async def update_me(payload: UserUpdate, user: CurrentUser, session: SessionDep) -> UserDetail:
    if payload.display_name is not None:
        user.display_name = payload.display_name
    if payload.avatar is not None:
        user.avatar = payload.avatar
    await session.commit()
    return UserDetail.model_validate(user)
