"""Profile endpoints."""
from fastapi import APIRouter

from database.repositories import ProfileRepository
from models.domain import UserProfile
from api.schemas import ProfileSchema

router = APIRouter(tags=["profile"])


@router.get("/profile", response_model=ProfileSchema)
def get_profile():
    repo = ProfileRepository()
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
def update_profile(profile: ProfileSchema):
    repo = ProfileRepository()
    repo.upsert(UserProfile(
        goals=profile.goals,
        equipment=profile.equipment,
        injuries=profile.injuries,
        preferences=profile.preferences,
    ))
    return profile
