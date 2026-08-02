# Deployment Guide - AI Helpdesk Ticket Assistant

This guide covers step-by-step options to deploy your AI Helpdesk Assistant to production or cloud hosting services.

---

## Option 1: One-Command Docker Deployment (Local or Cloud Server / VPS)

### Prerequisites
- Install [Docker](https://www.docker.com/) and [Docker Compose](https://docs.docker.com/compose/).

### Commands
```bash
# 1. Build and run container
docker compose up -d --build

# 2. Check live container logs
docker compose logs -f

# 3. Stop service
docker compose down
```
> The web application will be live at `http://your-server-ip:8000`.

---

## Option 2: Render (Free Cloud Hosting - Recommended)

1. Push your repository to **GitHub**.
2. Log into [Render.com](https://render.com/).
3. Click **New +** → **Web Service**.
4. Connect your GitHub repository.
5. Set:
   - **Environment**: `Python 3`
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `uvicorn backend.main:app --host 0.0.0.0 --port $PORT`
6. Click **Deploy Web Service**.

---

## Option 3: Railway / Fly.io / Heroku

### Using Railway
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login and deploy
railway login
railway up
```

---

## Option 4: Hugging Face Spaces (Docker / FastAPI)

1. Create a new Space on [Hugging Face](https://huggingface.co/spaces).
2. Choose **Docker** SDK.
3. Commit `Dockerfile`, `requirements.txt`, `backend/`, `frontend/`, `database/`, `services/`, `routes/`, `models/`, and `utils/`.
4. Hugging Face automatically builds and hosts your app on a free public HTTPS URL!
