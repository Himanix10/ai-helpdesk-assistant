from typing import Optional, List
from pydantic import BaseModel, Field
from datetime import datetime

# FAQ Schemas
class FAQBase(BaseModel):
    category: str = Field(..., example="Account", min_length=1)
    question: str = Field(..., example="I forgot my password.", min_length=3)
    answer: str = Field(..., example="Click 'Forgot Password' and follow instructions.", min_length=3)

class FAQCreate(FAQBase):
    pass

class FAQUpdate(BaseModel):
    category: Optional[str] = Field(None, min_length=1)
    question: Optional[str] = Field(None, min_length=3)
    answer: Optional[str] = Field(None, min_length=3)

class FAQResponse(FAQBase):
    id: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# Ticket Schemas
class TicketClassifyRequest(BaseModel):
    user_query: str = Field(..., min_length=1, description="Support ticket text query submitted by user.")

class MatchedFAQInfo(BaseModel):
    id: int
    question: str
    answer: str
    category: str

class TicketClassifyResponse(BaseModel):
    id: Optional[int] = None
    user_query: str
    predicted_category: str
    similarity_score: float
    status: str  # "Matched" or "Escalated"
    threshold: float
    matched_faq: Optional[MatchedFAQInfo] = None
    recommendation: str

class TicketResponse(BaseModel):
    id: int
    user_query: str
    predicted_category: str
    similarity_score: float
    status: str
    matched_faq_id: Optional[int] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True

# Clustering Schemas
class ClusterGroup(BaseModel):
    cluster_id: int
    theme_keywords: List[str]
    ticket_count: int
    sample_queries: List[str]

class ClusterResponse(BaseModel):
    num_clusters: int
    clusters: List[ClusterGroup]

# Analytics Schemas
class CategoryStat(BaseModel):
    category: str
    count: int

class AnalyticsResponse(BaseModel):
    total_tickets: int
    matched_count: int
    escalated_count: int
    match_rate_percentage: float
    category_distribution: List[CategoryStat]
