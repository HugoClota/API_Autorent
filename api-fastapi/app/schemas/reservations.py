
from datetime import datetime, timezone
from decimal import Decimal
from typing import Annotated, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    AwareDatetime,
    model_validator
)


PositiveId = Annotated[
    int,
    Field(gt=0, le=9223372036854775807)
]


ReservationStatus = Literal[
    "pending",
    "confirmed",
    "in_progress",
    "completed",
    "cancelled"
]


class ReservationCreate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    car_id: PositiveId
    pickup_branch_id: PositiveId
    return_branch_id: PositiveId

    pickup_at: AwareDatetime
    return_at: AwareDatetime

    @model_validator(mode="after")
    def validate_dates(self):

        self.pickup_at = self.pickup_at.astimezone(
            timezone.utc
        )

        self.return_at = self.return_at.astimezone(
            timezone.utc
        )

        if self.return_at <= self.pickup_at:

            raise ValueError(
                "La devolucion debe ser posterior a la recogida"
            )

        if self.pickup_at <= datetime.now(timezone.utc):

            raise ValueError(
                "La fecha de recogida debe estar en el futuro"
            )

        return self


class ReservationUpdate(ReservationCreate):
    pass


class ReservationStatusUpdate(BaseModel):

    model_config = ConfigDict(extra="forbid")

    status: ReservationStatus


class ReservationResponse(BaseModel):

    id: int
    user_id: int
    car_id: int
    pickup_branch_id: int
    return_branch_id: int

    pickup_at: datetime
    return_at: datetime

    status: ReservationStatus
    total_price: Decimal
    created_at: datetime


class ReservationDetail(ReservationResponse):

    user_email: str
    first_name: str
    last_name: str

    license_plate: str
    brand: str
    model_name: str

    pickup_branch: str
    return_branch: str


class ReservationDeleteResponse(BaseModel):

    message: str
    reservation: ReservationResponse
