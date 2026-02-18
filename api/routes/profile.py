"""Profile endpoints."""
from fastapi import APIRouter, Depends

from database.repositories import ProfileRepository
from models.domain import UserProfile
from api.schemas import ProfileSchema
from api.auth import get_current_user_id

router = APIRouter(tags=["profile"])


@router.get("/profile", response_model=ProfileSchema)
def get_profile(user_id: int = Depends(get_current_user_id)):
    repo = ProfileRepository(user_id=user_id)
    profile = repo.get()
    if profile is None:
        return ProfileSchema()
    return ProfileSchema(
        goals=profile.goals,
        equipment=profile.equipment,
        injuries=profile.injuries,
        preferences=profile.preferences,
    )


@router.put("/profile", response_model=ProfileSchema)
def update_profile(profile: ProfileSchema, user_id: int = Depends(get_current_user_id)):
    repo = ProfileRepository(user_id=user_id)
    repo.upsert(UserProfile(
        goals=profile.goals,
        equipment=profile.equipment,
        injuries=profile.injuries,
        preferences=profile.preferences,
    ))
    return profile
