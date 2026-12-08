from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.schemas import MAX_ID, TransferCreate, TransferResponse

router = APIRouter()


@router.post("/transfers", response_model=TransferResponse, status_code=201)
def create_transfer(data: TransferCreate, db: Session = Depends(get_db)):
    return services.create_transfer(db, data)


@router.get("/transfers/{transfer_id}", response_model=TransferResponse)
def get_transfer(
    transfer_id: int = Path(gt=0, le=MAX_ID), db: Session = Depends(get_db)
):
    return services.get_transfer(db, transfer_id)


@router.patch("/transfers/{transfer_id}/cancel", response_model=TransferResponse)
def cancel_transfer(
    transfer_id: int = Path(gt=0, le=MAX_ID), db: Session = Depends(get_db)
):
    return services.cancel_transfer(db, transfer_id)
