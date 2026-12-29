from datetime import datetime, timezone
from http import HTTPStatus
from uuid import UUID

import httpx
import pytest
from pydantic import ValidationError
from respx.router import MockRouter

from pybotx import (
    Bot,
    BotAccountWithSecret,
    HandlerCollector,
    lifespan_wrapper,
)
from pybotx.client.voex_api.exceptions import ConferenceNotFoundError
from pybotx.client.voex_api.get_conference import BotXAPIGetConferenceResult
from pybotx.models.conference import Conference
from pybotx.models.enums import ConferenceLinkTypes

pytestmark = [
    pytest.mark.asyncio,
    pytest.mark.mock_authorization,
    pytest.mark.usefixtures("respx_mock"),
]


@pytest.mark.parametrize(
    ("link", "has_schedule"),
    [
        ("https://example.com/join", False),
        (None, False),
        ("https://example.com/join", True),
    ],
)
async def test__get_conference__succeed(
    respx_mock: MockRouter,
    host: str,
    bot_id: UUID,
    bot_account: BotAccountWithSecret,
    link: str | None,
    has_schedule: bool,
) -> None:
    # - Arrange -
    call_id = "a465f0f3-1354-491c-8f11-f400164295cb"
    member1 = "dcfa5a7c-7cc4-4c89-b6c0-80325604f9f4"
    member2 = "6fa5f1e9-1453-0ad7-2d6d-b791467e382a"

    schedule = {
        "creator": member1,
        "organizer": member2 if has_schedule else None,
        "start_at": "2026-12-01T07:00:00.000000Z",
        "end_at": "2026-12-01T08:00:00.000000Z" if has_schedule else None,
        "timezone_id": "Europe/Moscow",
        "link_type": "trusts",
    }
    name = "Test Conference"
    endpoint = respx_mock.get(
        f"https://{host}/api/v3/botx/voex/conferences/{call_id}",
        headers={"Authorization": "Bearer token"},
    ).mock(
        return_value=httpx.Response(
            HTTPStatus.OK,
            json={
                "status": "ok",
                "result": {
                    "call_id": call_id,
                    "name": name,
                    "link": link,
                    "members": [
                        member1,
                        member2,
                    ],
                    **schedule,
                },
            },
        ),
    )

    built_bot = Bot(collectors=[HandlerCollector()], bot_accounts=[bot_account])

    # - Act -
    async with lifespan_wrapper(built_bot) as bot:
        call = await bot.get_conference(
            bot_id=bot_id,
            call_id=UUID(call_id),
        )

    # - Assert -
    assert call == Conference(
        id=UUID(call_id),
        name=name,
        link=link,
        members=[
            UUID(member1),
            UUID(member2),
        ],
        creator=UUID(member1),
        organizer=UUID(member2) if has_schedule else None,
        start_at=datetime(2026, 12, 1, 7, tzinfo=timezone.utc),
        end_at=datetime(2026, 12, 1, 8, tzinfo=timezone.utc) if has_schedule else None,
        timezone_id="Europe/Moscow",
        link_type=ConferenceLinkTypes.TRUSTS,
    )

    assert endpoint.called


@pytest.mark.parametrize(
    "field", ["call_id", "creator", "start_at", "timezone_id", "link_type"]
)
async def test__get_conference_result__required_fields(field: str) -> None:
    result: dict[str, object] = {
        "call_id": "a465f0f3-1354-491c-8f11-f400164295cb",
        "name": "Test Conference",
        "link": None,
        "members": [],
        "creator": "dcfa5a7c-7cc4-4c89-b6c0-80325604f9f4",
        "start_at": "2026-12-01T07:00:00.000000Z",
        "timezone_id": "Europe/Moscow",
        "link_type": "trusts",
    }
    if field == "call_id":
        result["id"] = result.pop("call_id")
    else:
        del result[field]

    with pytest.raises(ValidationError) as exc:
        BotXAPIGetConferenceResult.model_validate(result)

    assert exc.value.errors()[0]["loc"] == (field,)


async def test__get_conference__call_not_found(
    respx_mock: MockRouter,
    host: str,
    bot_id: UUID,
    bot_account: BotAccountWithSecret,
) -> None:
    # - Arrange -
    call_id = "4f60d594-21cb-52b4-8b04-8eb73c05085e"

    endpoint = respx_mock.get(
        f"https://{host}/api/v3/botx/voex/conferences/{call_id}",
        headers={"Authorization": "Bearer token"},
    ).mock(
        return_value=httpx.Response(
            HTTPStatus.NOT_FOUND,
            json={
                "error_data": {
                    "call_id": call_id,
                },
                "errors": ["Conference with specified call_id not found."],
                "reason": "not_found",
                "status": "error",
            },
        ),
    )

    built_bot = Bot(collectors=[HandlerCollector()], bot_accounts=[bot_account])

    # - Act -
    async with lifespan_wrapper(built_bot) as bot:
        with pytest.raises(ConferenceNotFoundError) as exc:
            await bot.get_conference(
                bot_id=bot_id,
                call_id=UUID(call_id),
            )

    # - Assert -
    assert "not_found" in str(exc.value)
    assert endpoint.called
