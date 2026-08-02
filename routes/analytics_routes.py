from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func
from database.connection import get_db
from database.models import Ticket
from models.schemas import AnalyticsResponse, CategoryStat

router = APIRouter(prefix="/analytics", tags=["Analytics"])

@router.get("/distribution", response_model=AnalyticsResponse)
def get_ticket_distribution(db: Session = Depends(get_db)):
    """
    GET /analytics/distribution
    Returns ticket volume, match vs escalation metrics, and category breakdown.
    """
    total_tickets = db.query(Ticket).count()
    matched_count = db.query(Ticket).filter(Ticket.status == "Matched").count()
    escalated_count = db.query(Ticket).filter(Ticket.status == "Escalated").count()

    match_rate = round((matched_count / total_tickets * 100), 1) if total_tickets > 0 else 0.0

    category_counts = (
        db.query(Ticket.predicted_category, func.count(Ticket.id))
        .group_by(Ticket.predicted_category)
        .all()
    )

    distribution = [
        CategoryStat(category=cat if cat else "Unknown", count=cnt)
        for cat, cnt in category_counts
    ]

    return AnalyticsResponse(
        total_tickets=total_tickets,
        matched_count=matched_count,
        escalated_count=escalated_count,
        match_rate_percentage=match_rate,
        category_distribution=distribution
    )
