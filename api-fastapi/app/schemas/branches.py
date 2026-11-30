
from datetime import time
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator


class BranchCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    name: str = Field(min_length=1, max_length=100)
    address: str = Field(min_length=1, max_length=255)
    city: str = Field(min_length=1, max_length=100)
    postal_code: str = Field(min_length=1, max_length=10)
    phone: str = Field(min_length=1, max_length=20)

    opening_time: time
    closing_time: time

    latitude: Decimal | None = Field(
        default=None,
        ge=-90,
        le=90,
        max_digits=9,
        decimal_places=6
    )

    longitude: Decimal | None = Field(
        default=None,
        ge=-180,
        le=180,
        max_digits=9,
        decimal_places=6
    )

    @model_validator(mode="after")
    def validate_hours(self):
        if (
            self.opening_time.tzinfo is not None
            or self.closing_time.tzinfo is not None
        ):
            raise ValueError(
                "Los horarios no deben incluir zona horaria"
            )

        if self.closing_time <= self.opening_time:
            raise ValueError(
                "La hora de cierre debe ser posterior a la de apertura"
            )

        return self


class BranchUpdate(BranchCreate):
    pass


class BranchResponse(BaseModel):

    id: int
    name: str
    address: str
    city: str
    postal_code: str
    phone: str
    opening_time: time
    closing_time: time
    latitude: Decimal | None
    longitude: Decimal | None

class BranchDeleteResponse(BaseModel):
    message: str
    branch: BranchResponse