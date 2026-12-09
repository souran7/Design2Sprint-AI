# Design2Sprint AI 🚀

**From Design to Enterprise Agile Workspace in Seconds.**

Design2Sprint AI is a revolutionary developer tool that takes your UI wireframes or mockups and instantly reverse-engineers a complete enterprise software architecture, database schema, API contracts, and a full Agile implementation backlog.





## 🌟 Key Features

- **Multi-Modal AI Engine**: Powered by Google's Gemini 2.5 Flash, it "reads" your UI to infer business logic, personas, and workflows.
- **Dynamic Sizing & Architecture**: Deterministically analyzes complexity to recommend the exact team size, sprint duration, and system architecture (Monolith vs Microservices).
- **Interactive System Architecture**: Auto-generates a visual `ReactFlow` node-edge graph detailing your recommended cloud architecture.
- **Domain & Database Design**: Extracts entities and creates a complete relational schema with mapped foreign keys.
- **REST APIs & RBAC Auth**: Drafts your core API contracts and Role-Based Access Control matrix.
- **Jira Export**: Instantly exports a `.json` payload formatted for direct import into Jira, including Epics, technical User Stories, QA Acceptance Criteria, and DevOps tasks.
- **Observability**: Tracks API latency, estimated costs, and token usage for every pipeline stage.

## 🛠️ Technology Stack

- **Frontend**: Next.js 14, React, Tailwind CSS, Lucide Icons, React Flow, Framer Motion
- **Backend**: FastAPI (Python), SQLAlchemy, PostgreSQL
- **Orchestration**: Celery (Async background tasks), Redis (Message Broker)
- **AI Models**: Google Gemini 2.5 Flash (via `google-genai` / `google.generativeai` SDK)

---

## 💻 Local Setup Instructions

This project runs locally using a Python virtual environment and local Node.js execution.

### 1. Prerequisites
- **Python 3.10+**
- **Node.js 18+**
- **PostgreSQL**: Running locally with a database named `design2sprint`.
- **Redis**: Running locally on `redis://localhost:6379/0`.

### 2. Backend Setup

```bash
cd backend

# Create and activate virtual environment
python -m venv venv
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

Set up your environment variables:
Create `.env` inside `backend/` and add your Gemini API Key:
```env
GEMINI_API_KEY="your-gemini-api-key-here"
DATABASE_URL="postgresql://postgres:password@localhost/design2sprint"
CELERY_BROKER_URL="redis://localhost:6379/0"
CELERY_RESULT_BACKEND="redis://localhost:6379/0"
```

### 3. Frontend Setup

```bash
cd frontend
npm install
```

Create `.env.local` inside `frontend/`:
```env
NEXT_PUBLIC_API_URL="http://localhost:8000"
```

---

## 🚀 Running the Application

You will need **3 terminal windows** to run the complete local stack:

**Terminal 1: Celery Worker (Backend Directory)**
```bash
cd backend
venv\Scripts\activate
celery -A app.worker.celery worker --pool=solo --loglevel=info
```

**Terminal 2: FastAPI Server (Backend Directory)**
```bash
cd backend
venv\Scripts\activate
uvicorn app.main:app --reload
```

**Terminal 3: Next.js Frontend (Frontend Directory)**
```bash
cd frontend
npm run dev
```

Finally, open your browser and navigate to:
👉 **http://localhost:3000** (or whichever port Next.js boots on, e.g., 3003)

---

## 📂 Project Structure

```
├── backend/
│   ├── app/
│   │   ├── ai/          # Gemini AI provider wrappers
│   │   ├── api/         # FastAPI endpoints & SSE streams
│   │   ├── models/      # SQLAlchemy DB models
│   │   ├── prompts/     # Core system prompt files (.md)
│   │   ├── schemas/     # Pydantic validation schemas
│   │   ├── services/    # 5-stage orchestration logic
│   │   └── worker/      # Celery task definitions
│   └── uploads/         # Temporary image storage
│
├── frontend/
│   └── src/
│       ├── app/         # Next.js App Router (Pages & Layout)
│       ├── components/  # React Components (UploadArea, etc)
│       └── lib/         # Utility functions
```
