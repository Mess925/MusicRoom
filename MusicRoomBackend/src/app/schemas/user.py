"""Request and response schemas for the signed-in user's profile."""

import uuid
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

DisplayName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=50)]
# The iOS app's built-in avatars. Photo uploads need file storage, which does not exist yet.
PresetAvatarId = Annotated[str, StringConstraints(pattern=r"^(male|female)-[1-8]$")]


class UserUpdate(BaseModel):
    """Fields left out (or null) keep their current value."""

    display_name: DisplayName | None = None
    avatar: PresetAvatarId | None = Field(default=None, examples=["female-3"])


class UserDetail(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    email: str
    display_name: str | None
    avatar: str | None
