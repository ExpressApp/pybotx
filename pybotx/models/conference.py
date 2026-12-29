from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from pybotx.models.enums import ConferenceLinkTypes


@dataclass(slots=True)
class Conference:
    id: UUID
    name: str
    link: str | None
    members: list[UUID]
    creator: UUID
    organizer: UUID | None
    start_at: datetime
    end_at: datetime | None
    timezone_id: str
    link_type: ConferenceLinkTypes
