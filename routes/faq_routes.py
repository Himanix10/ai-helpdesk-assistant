from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from database.connection import get_db
from models.schemas import FAQCreate, FAQUpdate, FAQResponse
from services.faq_service import FAQService

router = APIRouter(prefix="/faqs", tags=["FAQs"])

@router.get("", response_model=List[FAQResponse])
def list_faqs(category: Optional[str] = None, db: Session = Depends(get_db)):
    """
    GET /faqs
    Retrieves knowledge base FAQs, optionally filtered by category.
    """
    return FAQService.get_all_faqs(db, category=category)

@router.post("", response_model=FAQResponse, status_code=status.HTTP_201_CREATED)
def create_faq(faq_in: FAQCreate, db: Session = Depends(get_db)):
    """
    POST /faqs
    Creates a new FAQ in the Knowledge Base and automatically rebuilds AI vector embeddings.
    """
    return FAQService.create_faq(db, faq_in)

@router.put("/{faq_id}", response_model=FAQResponse)
def update_faq(faq_id: int, faq_in: FAQUpdate, db: Session = Depends(get_db)):
    """
    PUT /faqs/{id}
    Updates an existing FAQ and syncs AI vector index.
    """
    updated_faq = FAQService.update_faq(db, faq_id, faq_in)
    if not updated_faq:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"FAQ with ID {faq_id} not found."
        )
    return updated_faq

@router.delete("/{faq_id}", status_code=status.HTTP_200_OK)
def delete_faq(faq_id: int, db: Session = Depends(get_db)):
    """
    DELETE /faqs/{id}
    Deletes an FAQ and updates AI vector index.
    """
    success = FAQService.delete_faq(db, faq_id)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"FAQ with ID {faq_id} not found."
        )
    return {"message": f"FAQ {faq_id} deleted successfully and AI embeddings rebuilt."}

@router.post("/rebuild-embeddings", status_code=status.HTTP_200_OK)
def rebuild_embeddings(db: Session = Depends(get_db)):
    """
    POST /faqs/rebuild-embeddings
    Manually triggers AI embedding re-indexing for all active FAQs.
    """
    FAQService.sync_ai_embeddings(db)
    return {"message": "AI vector index rebuilt successfully."}
