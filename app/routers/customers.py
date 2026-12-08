from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session

from app import services
from app.database import get_db
from app.schemas import MAX_ID, TransferResponse, TransferStatus

router = APIRouter()


@router.get("/customers/{customer_id}/transfers", response_model=list[TransferResponse])
def list_customer_transfers(
    customer_id: int = Path(gt=0, le=MAX_ID),
    # Not named "status" so it does not hide fastapi.status; the URL still uses ?status=
    status_filter: TransferStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
):
    return services.list_customer_transfers(db, customer_id, status_filter)
