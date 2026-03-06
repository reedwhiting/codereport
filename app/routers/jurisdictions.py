"""Browse and search jurisdictions."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Jurisdiction, State, County, ParsedReport
from app.schemas import StatsResponse

router = APIRouter(prefix="/api/v1", tags=["jurisdictions"])


@router.get("/jurisdictions")
def list_jurisdictions(
    state: str = Query(None, description="Filter by state code (e.g. AZ)"),
    q: str = Query(None, description="Search by name"),
    db: Session = Depends(get_db),
):
    query = db.query(Jurisdiction).join(State)
    if state:
        query = query.filter(State.code == state.upper())
    if q:
        query = query.filter(Jurisdiction.name.ilike(f"%{q}%"))
    results = query.order_by(Jurisdiction.name).all()
    return [
        {
            "id": j.id,
            "name": j.name,
            "type": j.jurisdiction_type,
            "state": j.state.code,
            "irc_edition": j.irc_edition,
            "iecc_edition": j.iecc_edition,
            "code_enforced": j.code_enforced,
        }
        for j in results
    ]


@router.get("/stats", response_model=StatsResponse)
def stats(db: Session = Depends(get_db)):
    return StatsResponse(
        total_jurisdictions=db.query(Jurisdiction).count(),
        total_states=db.query(State).count(),
        total_counties=db.query(County).count(),
        total_parsed_reports=db.query(ParsedReport).count(),
    )


@router.get("/health")
def health():
    return {"status": "ok"}
