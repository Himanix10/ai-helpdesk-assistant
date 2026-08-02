from typing import List, Optional
from sqlalchemy.orm import Session
from database.models import FAQ
from models.schemas import FAQCreate, FAQUpdate
from services.ai_service import ai_service
from utils.logger import logger

class FAQService:
    @staticmethod
    def get_all_faqs(db: Session, category: Optional[str] = None) -> List[FAQ]:
        query = db.query(FAQ)
        if category:
            query = query.filter(FAQ.category == category)
        return query.order_by(FAQ.id.desc()).all()

    @staticmethod
    def get_faq_by_id(db: Session, faq_id: int) -> Optional[FAQ]:
        return db.query(FAQ).filter(FAQ.id == faq_id).first()

    @staticmethod
    def create_faq(db: Session, faq_in: FAQCreate) -> FAQ:
        faq = FAQ(
            category=faq_in.category.strip(),
            question=faq_in.question.strip(),
            answer=faq_in.answer.strip()
        )
        db.add(faq)
        db.commit()
        db.refresh(faq)
        
        # Trigger vector index rebuild after creation
        FAQService.sync_ai_embeddings(db)
        return faq

    @staticmethod
    def update_faq(db: Session, faq_id: int, faq_in: FAQUpdate) -> Optional[FAQ]:
        faq = db.query(FAQ).filter(FAQ.id == faq_id).first()
        if not faq:
            return None

        if faq_in.category is not None:
            faq.category = faq_in.category.strip()
        if faq_in.question is not None:
            faq.question = faq_in.question.strip()
        if faq_in.answer is not None:
            faq.answer = faq_in.answer.strip()

        db.commit()
        db.refresh(faq)

        # Trigger vector index rebuild after update
        FAQService.sync_ai_embeddings(db)
        return faq

    @staticmethod
    def delete_faq(db: Session, faq_id: int) -> bool:
        faq = db.query(FAQ).filter(FAQ.id == faq_id).first()
        if not faq:
            return False

        db.delete(faq)
        db.commit()

        # Trigger vector index rebuild after deletion
        FAQService.sync_ai_embeddings(db)
        return True

    @staticmethod
    def sync_ai_embeddings(db: Session):
        faqs = db.query(FAQ).all()
        faq_dicts = [f.to_dict() for f in faqs]
        logger.info(f"Syncing AI vector embeddings for {len(faq_dicts)} FAQs...")
        ai_service.rebuild_faq_index(faq_dicts)
