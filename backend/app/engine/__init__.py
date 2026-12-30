"""The rules engine as the server sees it. How it is built and run: backend/AGENTS.md.

``contract.py`` is generated: see contracts/README.md.
"""

from app.engine.client import (
    Applied,
    EngineFault,
    EngineHealth,
    NewGame,
    Refused,
    apply_move,
    bot_move,
    check_health,
    draw_entropy,
    first_state,
    knows_rules,
    legal_moves,
    new_game,
    view,
)

__all__ = [
    "Applied",
    "EngineFault",
    "EngineHealth",
    "NewGame",
    "Refused",
    "apply_move",
    "bot_move",
    "check_health",
    "draw_entropy",
    "first_state",
    "knows_rules",
    "legal_moves",
    "new_game",
    "view",
]
