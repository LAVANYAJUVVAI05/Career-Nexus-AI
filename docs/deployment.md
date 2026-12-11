# Production Deployment Guide — Career Nexus AI

> **Important:** Local SQLite storage is ephemeral on cloud PaaS hosts. Always configure a **Managed PostgreSQL** database for production.

## 1. Database (Managed PostgreSQL)
Create a PostgreSQL database (e.g., Neon, Supabase, or Render PostgreSQL) and copy the connection string:
`postgresql://USER:PASSWORD@HOST:5432/DBNAME`

## 2. Backend (Render)
1. Push this repository to GitHub.
2. Create a **New Web Service** on Render using `render.yaml` (Root Directory: `backend`).
3. Set environment variables:
   - `DATABASE_URL`: your PostgreSQL connection string
   - `SECRET_KEY`: a strong random 32+ character string
   - `CORS_ORIGINS`: your Vercel frontend URL (e.g., `https://career-nexus-ai.vercel.app`)
4. Build command: `pip install -r requirements.txt`
5. Start command: `alembic upgrade head && uvicorn app.main:app --host 0.0.0.0 --port $PORT`
6. Verify health endpoint: `GET https://<your-backend>/api/health`

## 3. Frontend (Vercel)
1. Import the repository on Vercel with Root Directory set to `frontend`.
2. `frontend/vercel.json` handles React Router SPA rewrites.
3. Set environment variable:
   - `VITE_API_BASE_URL`: `https://<your-backend>/api`
4. Build command: `npm run build`, Output directory: `dist`.
