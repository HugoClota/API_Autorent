
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field


class CarCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    car_model_id: int = Field(
        gt=0,
        le=9223372036854775807
    )

    branch_id: int = Field(
        gt=0,
        le=9223372036854775807
    )

    license_plate: str = Field(
        min_length=1,
        max_length=15
    )

    color: str = Field(
        min_length=1,
        max_length=30
    )

    year: int = Field(
        ge=1990,
        le=32767
    )

    mileage_km: int = Field(
        default=0,
        ge=0,
        le=2147483647
    )

    is_available: bool = True


class CarUpdate(CarCreate):

    mileage_km: int = Field(
        ge=0,
        le=2147483647
    )

    is_available: bool


class CarResponse(BaseModel):

    id: int
    car_model_id: int
    branch_id: int
    license_plate: str
    color: str
    year: int
    mileage_km: int
    is_available: bool


class CarDetail(CarResponse):

    brand: str
    model_name: str
    daily_price: Decimal
    branch_name: str


class CarDeleteResponse(BaseModel):

    message: str
    car: CarResponse
