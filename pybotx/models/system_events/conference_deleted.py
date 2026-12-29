from dataclasses import dataclass
from typing import Any, Literal
from uuid import UUID

from pybotx.models.api_base import VerifiedPayloadBaseModel
from pybotx.models.base_command import (
    BaseBotAPIContext,
    BotAPIBaseCommand,
    BotAPIBaseSystemEventPayload,
    BotCommandBase,
)
from pybotx.models.bot_account import BotAccount
from pybotx.models.enums import BotAPISystemEventTypes, ConferenceSourceTypes
from pydantic import Field


@dataclass(slots=True)
class ConferenceDeletedEvent(BotCommandBase):
    """Event `system:conference_deleted`.

    Attributes:
        call_id: id conference.
        source: source of conference deletion.
    """

    call_id: UUID
    source: ConferenceSourceTypes = ConferenceSourceTypes.MESSAGING


class BotAPIConferenceDeleteData(VerifiedPayloadBaseModel):
    call_id: UUID
    source: ConferenceSourceTypes = ConferenceSourceTypes.MESSAGING


class BotAPIConferenceDeletedPayload(BotAPIBaseSystemEventPayload):
    body: Literal[BotAPISystemEventTypes.CONFERENCE_DELETED]
    data: BotAPIConferenceDeleteData


class BotAPIConferenceDeleted(BotAPIBaseCommand):
    payload: BotAPIConferenceDeletedPayload = Field(..., alias="command")
    sender: BaseBotAPIContext = Field(..., alias="from")

    def to_domain(self, raw_command: dict[str, Any]) -> ConferenceDeletedEvent:
        return ConferenceDeletedEvent(
            bot=BotAccount(
                id=self.bot_id,
                host=self.sender.host,
            ),
            raw_command=raw_command,
            call_id=self.payload.data.call_id,
            source=self.payload.data.source,
        )
