from fastapi import APIRouter

from app.api.dependencies import CurrentUser
from app.models import User
from app.schemas.account import MeResponse

router = APIRouter(tags=["account"])


@router.get("/me", response_model=MeResponse)
async def read_me(user: CurrentUser) -> User:
    return user
