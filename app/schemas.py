from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel


# Largest value a PostgreSQL BIGINT can hold. A bigger id would make the database
# raise an error (a 500), so it is rejected as invalid input (a 400) instead.
MAX_ID = 9223372036854775807


class TransferStatus(StrEnum):
    PENDING = "PENDING"
    PAID = "PAID"
    FAILED = "FAILED"
    CANCELLED = "CANCELLED"


class TransferCreate(BaseModel):
    # JSON uses camelCase (customerId); Python uses snake_case.
    # extra="forbid": a client that sends fee, total or status gets a clear 400.
    model_config = ConfigDict(
        alias_generator=to_camel, populate_by_name=True, extra="forbid"
    )

    customer_id: int = Field(gt=0, le=MAX_ID)
    recipient_id: int = Field(gt=0, le=MAX_ID)
    amount: Decimal = Field(
        ge=Decimal("10.00"), le=Decimal("1000.00"), decimal_places=2
    )


class TransferResponse(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel, populate_by_name=True, from_attributes=True
    )

    id: int
    customer_id: int
    recipient_id: int
    amount: Decimal
    fee: Decimal
    total: Decimal
    status: TransferStatus
    created_at: datetime
