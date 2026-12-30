from fastapi import Depends

from app.dependencies import get_repository
from app.modules.mail.repository import OutboxRepository
from app.modules.mail.service import Outbox


def get_outbox(
    repo: OutboxRepository = Depends(get_repository(OutboxRepository)),
) -> Outbox:
    return Outbox(repo)
