"""Module for including all the app's routers"""

from fastapi import APIRouter

from app.modules.chat.routers import chat_router
from app.modules.friends.routers import friends_router
from app.modules.games.routers import games_router
from app.modules.history.routers import history_router
from app.modules.matchmaking.routers import queue_router
from app.modules.moderation.routers import blocks_router, reports_router
from app.modules.play.routers import play_router
from app.modules.ratings.routers import ratings_router
from app.modules.rooms.routers import rooms_router
from app.user.auth.routers import auth_router
from app.user.routers import user_router


def get_app_router() -> APIRouter:
    router = APIRouter()

    router.include_router(
        auth_router,
        prefix="/auth",
        tags=["auth"],
    )

    router.include_router(
        user_router,
        prefix="/users",
        tags=["users"],
    )

    router.include_router(games_router)
    router.include_router(chat_router)
    router.include_router(rooms_router)
    router.include_router(friends_router)
    router.include_router(ratings_router)
    router.include_router(history_router)
    router.include_router(queue_router)
    router.include_router(blocks_router)
    router.include_router(reports_router)

    router.include_router(play_router)

    return router
