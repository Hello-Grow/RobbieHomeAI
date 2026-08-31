from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from ..database import Base, engine, get_db
from ..security.auth import require_api_key

router = APIRouter(prefix="/api/data", tags=["privacy"], dependencies=[Depends(require_api_key)])

@router.delete("")
def delete_my_data(db: Session = Depends(get_db)):
    # Deliberately preserves the schema; a fresh setup can follow without migrations.
    for table in reversed(Base.metadata.sorted_tables):
        db.execute(table.delete())
    db.commit()
    return {"ok": True, "message": "All locally stored Home AI records were deleted."}
