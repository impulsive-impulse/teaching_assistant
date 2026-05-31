# teaching_assistant

Book-grounded RAG workbench for uploading a PDF, indexing it locally, and asking grounded questions with citations.

## Current Status

This repo is in the first implementation scaffold:

- `apps/api`: FastAPI backend with upload, indexing job, retrieval, and question endpoints.
- `apps/web`: Vite React TypeScript frontend scaffold with a three-pane workbench.
- `PLAN.md`: durable project memory.
- `TECH_DETAILS.md`: technical syllabus and decision explanations.

## Run Backend

```powershell
cd X:\teachingAssistant\apps\api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Set `OPENAI_API_KEY` in `apps/api/.env` to enable the GPT-4o online provider. Without it, the backend uses a clearly labeled development fallback answerer so upload/retrieval can still be tested.

## Run Frontend

```powershell
cd X:\teachingAssistant\apps\web
npm install
npm run dev
```

The frontend expects the API at `http://localhost:8000` by default.
