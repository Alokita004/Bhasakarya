"""Typed requests for the loopback native voice gateway."""

from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, StrictBool, StringConstraints

from .agent import Locale
from .contracts import Id, StrictModel, Version


class VoiceTicketInput(StrictModel):
    plant_id: Id
    session_id: Id
    context_version: Version


class VoiceTicketResult(BaseModel):
    ticket: str
    expires_at: datetime


class Frame(StrictModel):
    v: Literal[1]
    type: Annotated[str, StringConstraints(max_length=40)]
    id: Id
    payload: dict


class CorrectionProbe(StrictModel):
    asset_code: Annotated[str, StringConstraints(pattern=r'^[A-Za-z0-9-]{1,32}$')]
    quantity: Annotated[int, Field(strict=True, ge=1, le=100)]


class Start(StrictModel):
    ticket: Annotated[str, StringConstraints(pattern=r'^[A-Za-z0-9_-]{43}$')]
    id_token: Annotated[str, StringConstraints(min_length=1, max_length=8192)] | None = None
    locale: Locale
    mode: Literal['push_to_talk', 'barge_in']
    correction_probe: CorrectionProbe | None = None


class InputStart(StrictModel):
    allow_proposal: StrictBool = False


class Barge(StrictModel):
    generation: Annotated[int, Field(strict=True, ge=1, le=8)]
    playback_stop_ms: Annotated[int, Field(strict=True, ge=0, le=2000)] | None = None
    speech_onset_stop_ms: Annotated[int, Field(strict=True, ge=0, le=2000)] | None = None
    pre_roll_b64: Annotated[str, StringConstraints(min_length=856, max_length=5120)] | None = None


class AudioFrame(StrictModel):
    chunk_seq: Annotated[int, Field(strict=True, ge=0)]
    pcm_b64: Annotated[str, StringConstraints(min_length=4, max_length=856)]
