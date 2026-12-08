from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.fee import calculate_fee
from app.models import Customer, Recipient, Transfer
from app.schemas import TransferCreate, TransferStatus

# Services raise HTTPException directly. This is a deliberate simplification
# for a small app: it avoids a separate layer of custom error classes.


def create_transfer(db: Session, data: TransferCreate) -> Transfer:
    customer = db.get(Customer, data.customer_id)
    if customer is None:
        raise HTTPException(400, f"Customer {data.customer_id} does not exist")

    recipient = db.get(Recipient, data.recipient_id)
    if recipient is None:
        raise HTTPException(400, f"Recipient {data.recipient_id} does not exist")

    # The database enforces this too (transfers_recipient_owner_fk);
    # checking here gives the user a clear message instead of a constraint error.
    if recipient.customer_id != customer.id:
        raise HTTPException(
            400,
            f"Recipient {recipient.id} does not belong to customer {customer.id}",
        )

    # The client never sends fee, total or status: the backend decides them.
    fee = calculate_fee(data.amount)
    transfer = Transfer(
        customer_id=data.customer_id,
        recipient_id=data.recipient_id,
        amount=data.amount,
        fee=fee,
        total=data.amount + fee,
        status="PENDING",
    )
    db.add(transfer)
    db.commit()
    db.refresh(transfer)
    return transfer


def get_transfer(db: Session, transfer_id: int) -> Transfer:
    transfer = db.get(Transfer, transfer_id)
    if transfer is None:
        raise HTTPException(404, f"Transfer {transfer_id} not found")
    return transfer


def cancel_transfer(db: Session, transfer_id: int) -> Transfer:
    # with_for_update locks the row until commit, so two cancel requests at the
    # same moment cannot both pass the status check below.
    transfer = db.get(Transfer, transfer_id, with_for_update=True)
    if transfer is None:
        raise HTTPException(404, f"Transfer {transfer_id} not found")

    if transfer.status != "PENDING":
        raise HTTPException(
            409,
            f"Only PENDING transfers can be cancelled; this transfer is {transfer.status}",
        )

    transfer.status = "CANCELLED"
    db.commit()
    db.refresh(transfer)
    return transfer


def list_customer_transfers(
    db: Session, customer_id: int, status_filter: TransferStatus | None
) -> list[Transfer]:
    if db.get(Customer, customer_id) is None:
        raise HTTPException(404, f"Customer {customer_id} not found")

    query = select(Transfer).where(Transfer.customer_id == customer_id)
    if status_filter is not None:
        query = query.where(Transfer.status == status_filter.value)
    # id DESC as a tie-breaker keeps the order fixed when timestamps are equal.
    query = query.order_by(Transfer.created_at.desc(), Transfer.id.desc())
    return list(db.scalars(query))
