# Runbook

## Backend

```powershell
cd X:\teachingAssistant\apps\api
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --port 8000
```

Health check:

```powershell
Invoke-RestMethod http://localhost:8000/api/health
```

## Frontend

```powershell
cd X:\teachingAssistant\apps\web
npm install
npm run dev
```

Open `http://localhost:5173`.

## Data Reset

Stop the backend, then remove:

```text
apps/api/.local_data
```

## Common Issues

- If upload succeeds but indexing fails with an OCR message, the PDF likely has too little embedded text.
- If answers use the development fallback, set `OPENAI_API_KEY` in `apps/api/.env`.
- If frontend cannot reach the backend, confirm `VITE_API_BASE_URL` and CORS `ALLOWED_ORIGINS`.
