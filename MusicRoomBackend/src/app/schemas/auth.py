"""Request and response schemas for sign up, sign in and session tokens."""

from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, EmailStr, Field

# Stored and compared in lower case, so one address cannot make two accounts.
Email = Annotated[EmailStr, AfterValidator(str.lower)]

# The upper bound keeps a huge body from tying up the password hasher.
MAX_PASSWORD_LENGTH = 128


class SignUpRequest(BaseModel):
    email: Email
    password: str = Field(min_length=8, max_length=MAX_PASSWORD_LENGTH)


class SignInRequest(BaseModel):
    email: Email
    password: str = Field(max_length=MAX_PASSWORD_LENGTH)


class RefreshTokenRequest(BaseModel):
    refresh_token: str = Field(max_length=128)


class TokenPair(BaseModel):
    access_token: str = Field(description="Send as `Authorization: Bearer <access_token>`.")
    refresh_token: str = Field(description="Exchange once at `/auth/refresh` for a new pair.")
    token_type: Literal["bearer"] = "bearer"
    expires_in: int = Field(description="Seconds until the access token expires.")
