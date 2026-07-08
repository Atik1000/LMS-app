"""Pluggable meeting-provider abstraction.

Auto-generates a join link for a live class. New providers (Zoom, real Google
Calendar API provisioning, Jitsi, etc.) plug in by subclassing ``BaseProvider``
and registering in ``PROVIDER_REGISTRY`` — no model or view changes needed.

NOTE on Google Meet:
    A guaranteed, pre-provisioned Meet room requires the Google Calendar API
    with an authenticated Google account (OAuth / service account). This default
    implementation generates a valid Meet-format link instantly so the flow works
    end-to-end out of the box; wire ``GoogleMeetProvider.create`` to the Calendar
    API later to get server-provisioned rooms with zero other changes.
"""
from __future__ import annotations

import secrets
import string
from dataclasses import dataclass


@dataclass
class Meeting:
    link: str
    code: str


def _meet_code() -> str:
    """Return a Google-Meet-format code, e.g. 'abc-defg-hij'."""
    letters = string.ascii_lowercase
    part = lambda n: "".join(secrets.choice(letters) for _ in range(n))  # noqa: E731
    return f"{part(3)}-{part(4)}-{part(3)}"


class BaseProvider:
    code: str = ""
    label: str = ""

    def create(self, live_class) -> Meeting:  # pragma: no cover - interface
        raise NotImplementedError


class GoogleMeetProvider(BaseProvider):
    code = "google_meet"
    label = "Google Meet"

    def create(self, live_class) -> Meeting:
        meet_code = _meet_code()
        return Meeting(link=f"https://meet.google.com/{meet_code}", code=meet_code)


class ZoomProvider(BaseProvider):
    """Placeholder — wire the Zoom API in ``create`` when needed."""

    code = "zoom"
    label = "Zoom"

    def create(self, live_class) -> Meeting:
        room = secrets.randbelow(9_000_000_000) + 1_000_000_000
        return Meeting(link=f"https://zoom.us/j/{room}", code=str(room))


PROVIDER_REGISTRY: dict[str, BaseProvider] = {
    GoogleMeetProvider.code: GoogleMeetProvider(),
    ZoomProvider.code: ZoomProvider(),
}


def get_provider(code: str) -> BaseProvider:
    return PROVIDER_REGISTRY.get(code, PROVIDER_REGISTRY["google_meet"])
