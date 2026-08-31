"""Controlled command catalogue. Agents may request only these validated actions."""
from pydantic import BaseModel, Field


class OpenUrlInput(BaseModel):
    device: str = Field(min_length=1, max_length=64)
    url: str = Field(pattern=r"^https?://", max_length=2000)


class OpenApplicationInput(BaseModel):
    device: str = Field(min_length=1, max_length=64)
    application: str = Field(min_length=1, max_length=100)


ALLOWED_TOOLS = {"open_url": OpenUrlInput, "open_application": OpenApplicationInput}
