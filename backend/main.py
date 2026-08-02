import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.config import settings
from database.connection import init_db, SessionLocal
from database.seed import seed_initial_faqs
from services.faq_service import FAQService
from services.ai_service import ai_service
from routes import ticket_routes, faq_routes, analytics_routes
from utils.logger import logger

@asynccontextmanager
async def lifespan(app: FastAPI):
    # 1. Initialize SQLite Database & Tables
    logger.info("Initializing Helpdesk Assistant database...")
    init_db()

    # 2. Seed initial FAQs if database is empty
    db = SessionLocal()
    try:
        seed_initial_faqs(db)
        faqs = FAQService.get_all_faqs(db)
        faq_dicts = [f.to_dict() for f in faqs]
    finally:
        db.close()

    # 3. Load Sentence Transformer model & build vector index once at startup
    logger.info("Initializing AI Embedding Service...")
    ai_service.initialize(faq_dicts)
    logger.info("AI Service ready for ticket classification requests.")

    yield

    logger.info("Shutting down Helpdesk Assistant services...")

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="AI-powered Helpdesk Ticket Assistant with SentenceTransformers, FAISS vector search, SQLite, and React UI.",
    version="1.0.0",
    lifespan=lifespan
)

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API Routers
app.include_router(ticket_routes.router, prefix=settings.API_V1_STR)
app.include_router(faq_routes.router, prefix=settings.API_V1_STR)
app.include_router(analytics_routes.router, prefix=settings.API_V1_STR)

@app.get("/health")
def health_check():
    return {
        "status": "healthy",
        "service": settings.PROJECT_NAME,
        "ai_model_loaded": ai_service.is_initialized,
        "faq_count": len(ai_service.faqs_data)
    }

# Mount Frontend static files
frontend_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "frontend")
if os.path.exists(frontend_dir):
    app.mount("/static", StaticFiles(directory=frontend_dir), name="static")

@app.get("/")
def read_root():
    index_file = os.path.join(frontend_dir, "index.html")
    if os.path.exists(index_file):
        return FileResponse(index_file)
    return {"message": "AI Helpdesk Ticket Assistant API is running."}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
