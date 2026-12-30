"""Dependency factory functions for the ratings module."""

from fastapi import Depends

from app.dependencies import get_repository
from app.modules.ratings.repository import RatingRepository
from app.modules.ratings.service import RatingService


def get_rating_service(
    repo: RatingRepository = Depends(get_repository(RatingRepository)),
) -> RatingService:
    return RatingService(repo=repo)
