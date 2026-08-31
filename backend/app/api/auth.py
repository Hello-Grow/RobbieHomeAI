from fastapi import APIRouter, Depends
from ..security.auth import require_api_key

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.get("/status", dependencies=[Depends(require_api_key)])
def status():
    return {"authenticated": True}
