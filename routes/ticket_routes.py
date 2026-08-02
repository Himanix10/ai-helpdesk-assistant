from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database.connection import get_db
from database.models import Ticket
from models.schemas import TicketClassifyRequest, TicketClassifyResponse, TicketResponse, ClusterResponse
from services.ai_service import ai_service

router = APIRouter(prefix="/tickets", tags=["Tickets"])

@router.post("/classify", response_model=TicketClassifyResponse, status_code=status.HTTP_200_OK)
def classify_ticket(payload: TicketClassifyRequest, db: Session = Depends(get_db)):
    """
    POST /tickets/classify
    Validates user support query, computes AI sentence embedding, compares cosine similarity
    against Knowledge Base FAQs, stores query in database, and returns best matched answer or escalation.
    """
    query_text = payload.user_query.strip()
    if not query_text:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Ticket text cannot be empty or whitespace."
        )

    try:
        result = ai_service.classify_ticket(query_text)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI Processing error: {str(e)}"
        )

    # Save submission into SQLite ticket history table
    matched_faq_id = result["matched_faq"]["id"] if result.get("matched_faq") else None
    
    ticket_record = Ticket(
        user_query=result["user_query"],
        predicted_category=result["predicted_category"],
        similarity_score=result["similarity_score"],
        status=result["status"],
        matched_faq_id=matched_faq_id
    )
    db.add(ticket_record)
    db.commit()
    db.refresh(ticket_record)

    result["id"] = ticket_record.id
    return result

@router.get("/history", response_model=List[TicketResponse])
def get_ticket_history(limit: int = 20, db: Session = Depends(get_db)):
    """
    GET /tickets/history
    Returns recent ticket submission history.
    """
    tickets = db.query(Ticket).order_by(Ticket.id.desc()).limit(limit).all()
    return tickets

@router.post("/cluster", response_model=ClusterResponse)
def cluster_historical_tickets(k: int = 3, db: Session = Depends(get_db)):
    """
    POST /tickets/cluster
    Clusters historical support tickets using K-Means to identify top recurring support topics.
    """
    tickets = db.query(Ticket.user_query).all()
    queries = [t[0] for t in tickets if t[0]]

    if len(queries) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient historical tickets to perform clustering. Please submit at least 2 tickets first."
        )

    cluster_data = ai_service.cluster_tickets(queries, num_clusters=k)
    return cluster_data
