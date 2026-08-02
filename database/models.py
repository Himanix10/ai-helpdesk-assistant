from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, Float, DateTime, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class FAQ(Base):
    __tablename__ = "faqs"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    category = Column(String(50), nullable=False, index=True)
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    tickets = relationship("Ticket", back_populates="matched_faq")

    def to_dict(self):
        return {
            "id": self.id,
            "category": self.category,
            "question": self.question,
            "answer": self.answer,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
        }

class Ticket(Base):
    __tablename__ = "tickets"

    id = Column(Integer, primary_key=True, index=True, autoincrement=True)
    user_query = Column(Text, nullable=False)
    predicted_category = Column(String(50), nullable=False)
    similarity_score = Column(Float, nullable=False)
    status = Column(String(20), nullable=False)  # "Matched" or "Escalated"
    matched_faq_id = Column(Integer, ForeignKey("faqs.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    matched_faq = relationship("FAQ", back_populates="tickets")

    def to_dict(self):
        return {
            "id": self.id,
            "user_query": self.user_query,
            "predicted_category": self.predicted_category,
            "similarity_score": round(self.similarity_score, 4),
            "status": self.status,
            "matched_faq_id": self.matched_faq_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
