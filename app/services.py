from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.fee import calculate_fee
from app.models import Customer, Recipient, Transfer
from app.schemas import TransferCreate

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

