
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator
)


class LoginRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    email: str = Field(
        min_length=3,
        max_length=255
    )

    password: str = Field(
        min_length=1,
        max_length=72,
        repr=False
    )


class AuthUser(BaseModel):

    id: int
    email: str
    role: Literal["admin", "customer"]
    first_name: str
    last_name: str


class LoginResponse(BaseModel):

    message: str
    token: str
    token_type: str = "bearer"
    user: AuthUser


# Datos para cambiar la contraseña
class ChangePasswordRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    current_password: str = Field(
        min_length=1,
        max_length=72,
        repr=False
    )

    new_password: str = Field(
        min_length=12,
        max_length=72,
        repr=False
    )

    @field_validator(
        "current_password",
        "new_password"
    )
    @classmethod
    def validate_password_bytes(cls, value):

        if len(value.encode("utf-8")) > 72:

            raise ValueError(
                "La contraseña no puede superar los 72 bytes"
            )

        return value


class ChangePasswordResponse(BaseModel):

    message: str
