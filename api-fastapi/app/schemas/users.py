
from datetime import date, datetime
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator
)


CUSTOMER_FIELDS = (
    "document_type",
    "document_number",
    "driving_license_number",
    "driving_license_expiry",
    "birth_date",
    "phone",
    "address"
)


class UserProfile(BaseModel):

    model_config = ConfigDict(extra="forbid")

    email: str = Field(
        min_length=3,
        max_length=255,
        pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$"
    )

    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=150)

    document_type: Literal[
        "dni", "nie", "passport"
    ] | None = None

    document_number: str | None = Field(
        default=None,
        min_length=1,
        max_length=30
    )

    driving_license_number: str | None = Field(
        default=None,
        min_length=1,
        max_length=30
    )

    driving_license_expiry: date | None = None
    birth_date: date | None = None

    phone: str | None = Field(
        default=None,
        min_length=1,
        max_length=20
    )

    address: str | None = Field(
        default=None,
        min_length=1,
        max_length=255
    )

    @field_validator(
        "email",
        "first_name",
        "last_name",
        "document_number",
        "driving_license_number",
        "phone",
        "address",
        mode="before"
    )
    @classmethod
    def clean_text(cls, value):

        if isinstance(value, str):
            return value.strip()

        return value

    @field_validator("birth_date")
    @classmethod
    def validate_birth_date(cls, value):

        if value is not None and value >= date.today():
            raise ValueError(
                "La fecha de nacimiento debe ser anterior a hoy"
            )

        return value


class UserWithPassword(UserProfile):

    password: str = Field(
        min_length=12,
        max_length=72,
        repr=False
    )

    @field_validator("password")
    @classmethod
    def validate_password(cls, value):

        if len(value.encode("utf-8")) > 72:
            raise ValueError(
                "La contraseña no puede superar los 72 bytes"
            )

        return value


class UserCreate(UserWithPassword):

    role: Literal["admin", "customer"] = "customer"

    @model_validator(mode="after")
    def validate_customer(self):

        if self.role == "customer":

            missing = [
                field for field in CUSTOMER_FIELDS
                if getattr(self, field) is None
            ]

            if missing:
                raise ValueError(
                    "Faltan datos del cliente: "
                    + ", ".join(missing)
                )

        return self


class RegisterRequest(UserWithPassword):

    @model_validator(mode="after")
    def validate_customer(self):

        missing = [
            field for field in CUSTOMER_FIELDS
            if getattr(self, field) is None
        ]

        if missing:
            raise ValueError(
                "Faltan datos del cliente: "
                + ", ".join(missing)
            )

        return self


class UserUpdate(UserProfile):

    is_active: bool | None = None


class UserResponse(BaseModel):

    id: int
    email: str
    role: Literal["admin", "customer"]

    first_name: str
    last_name: str

    document_type: Literal[
        "dni", "nie", "passport"
    ] | None

    document_number: str | None
    driving_license_number: str | None
    driving_license_expiry: date | None
    birth_date: date | None

    phone: str | None
    address: str | None

    is_active: bool
    created_at: datetime


class UserDeleteResponse(BaseModel):

    message: str
    user: UserResponse
