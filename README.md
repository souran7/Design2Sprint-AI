# Design2Sprint AI

From Design to Agile Sprint in Seconds.

Upload your UI designs from Figma or Lovable. Our AI analyzes the components using OpenCV, Tesseract OCR, and OpenRouter, automatically generating ready-to-use Epics, User Stories, and Technical Tasks.

## Tech Stack
- **Frontend**: Next.js 15, React, Tailwind CSS
- **Backend**: FastAPI (Python), SQLAlchemy, PostgreSQL
- **Background Jobs**: Celery, Redis
- **AI & Vision**: OpenCV, Tesseract, OpenRouter API

## Prerequisites
- **Python 3.9+**
- **Node.js 18+**
- **PostgreSQL**: Install PostgreSQL and create a database named `design2sprint`.
- **Redis**: Install and run a local Redis server (default port `6379`).
- **Tesseract OCR**: Install Tesseract OCR on your machine and ensure it is added to your system's PATH.

## Local Setup & Run Instructions

This project runs completely in local development mode using a Python virtual environment and local Node.js execution.

### 1. PostgreSQL & Redis Setup

1. **PostgreSQL**:
   - Ensure your local Postgres server is running.
   - Create a database called `design2sprint` with username `postgres` and password `password`. (Or update `DATABASE_URL` in `backend/.env`).

2. **Redis**:
   - Start your local Redis server. It should be accessible at `redis://localhost:6379/0`.

### 2. Backend Setup (FastAPI & Celery)

Navigate to the `backend` directory and set up your Python virtual environment:

```bash
cd backend
python -m venv venv

# On Windows:
venv\Scripts\activate
# On macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
```

Create the environment file:
```bash
cp .env.example .env
# Edit .env and insert your OPENROUTER_API_KEY
```

### 3. Frontend Setup (Next.js)

Open a new terminal, navigate to the `frontend` directory, and install dependencies:

```bash
cd frontend
npm install
```

Create the local environment file:
```bash
cp .env.local.example .env.local
```

### 4. Running the Application (Development Workflow)

You will need to open **5 separate terminal windows** to run the complete local stack:

**Terminal 1: Redis Server**
Ensure your local Redis server is running (e.g., `redis-server` on macOS/Linux or via WSL/Windows service).

**Terminal 2: PostgreSQL Server**
Ensure your local PostgreSQL service is running and the database is accessible.

**Terminal 3: Celery Worker**
```bash
cd backend
# Activate venv first: venv\Scripts\activate
celery -A app.worker.celery worker --loglevel=info
# On Windows, you may need to add --pool=solo:
# celery -A app.worker.celery worker --loglevel=info --pool=solo
```

**Terminal 4: FastAPI Backend**
```bash
cd backend
# Activate venv first: venv\Scripts\activate
uvicorn app.main:app --reload
```

**Terminal 5: Next.js Frontend**
```bash
cd frontend
npm run dev
```

Finally, open your browser and navigate to:
```
http://localhost:3000
```
