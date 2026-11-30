
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ModelCreate(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    car_category_id: int = Field(
        gt=0,
        le=9223372036854775807
    )

    brand: str = Field(
        min_length=1,
        max_length=50
    )

    name: str = Field(
        min_length=1,
        max_length=100
    )

    fuel: Literal[
        "gasoline",
        "diesel",
        "electric"
    ]

    transmission: Literal[
        "manual",
        "automatic"
    ]

    seats: int = Field(
        gt=0,
        le=32767
    )

    trunk_capacity_liters: int = Field(
        gt=0,
        le=2147483647
    )

    daily_price: Decimal = Field(
        ge=0,
        max_digits=10,
        decimal_places=2
    )

    deposit_amount: Decimal = Field(
        ge=0,
        max_digits=10,
        decimal_places=2
    )

    image_url: str | None = Field(
        default=None,
        max_length=500
    )


class ModelUpdate(ModelCreate):
    pass


class ModelResponse(BaseModel):

    id: int
    car_category_id: int
    brand: str
    name: str
    fuel: Literal["gasoline", "diesel", "electric"]
    transmission: Literal["manual", "automatic"]
    seats: int
    trunk_capacity_liters: int
    daily_price: Decimal
    deposit_amount: Decimal
    image_url: str | None


class ModelDetail(ModelResponse):

    category_name: str


class ModelDeleteResponse(BaseModel):

    message: str
    model: ModelResponse
