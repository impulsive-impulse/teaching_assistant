# Book-Grounded RAG App Plan

This file is the durable project memory. Update it whenever we make an architectural decision, change scope, finish a milestone, or discover a constraint. A future session should be able to read this file and continue without needing prior chat history.

## Product Goal

Build a functioning application where a user can upload/drop a PDF, including a large book, then ask questions about the book and receive answers grounded only in that book's content, with citations/page references.

The app should support:

- Online mode using an API LLM such as OpenAI.
- Offline mode using a local machine model where practical.
- A React frontend influenced by the app at `X:\Plex`.
- A backend that is readable and reviewable by the user, who wants to stay in touch with the implementation.

## Current Machine Context

User machine:

- CPU: Snapdragon X 12-core X1E80100 @ 3.40 GHz
- RAM: 64 GB
- GPU: Qualcomm Adreno X1-85 GPU, 32 GB memory
- NPU: Snapdragon X Elite X1E80100 Qualcomm Hexagon NPU, 32 GB
- OS context: Windows on ARM/Snapdragon class machine

Implication:

- Local RAG indexing and local embeddings are feasible.
- Offline LLM inference is possible, but the Windows ARM/Snapdragon ecosystem is less mature than NVIDIA CUDA or Apple Silicon.
- Prefer designing provider interfaces so online and offline modes can share the same app flow.

## Initial Technical Direction

Target architecture:

```text
React frontend
  -> upload PDF
  -> view indexing status
  -> ask questions
  -> show grounded answer + citations/page refs

Backend API
  -> PDF parsing
  -> chunking
  -> embedding
  -> vector index
  -> retrieval
  -> optional reranking
  -> prompt construction
  -> LLM generation
  -> answer + citations

Provider layer
  -> Online LLM provider, likely OpenAI first
  -> Offline LLM provider, likely LM Studio local OpenAI-compatible server first
  -> Embedding provider abstraction for local/API embeddings
```

Recommended build order:

1. Build online path first as the correctness baseline.
2. Keep offline-compatible provider abstractions from the beginning.
3. Add offline mode through LM Studio or another local OpenAI-compatible server after upload/index/query works.
4. Explore Qualcomm/NPU-specific acceleration only after the main product loop is stable.

First scaffold note:

- The first runnable backend uses a clearly labeled local hashing embedding provider as a bootstrap path. This keeps upload, indexing, retrieval, citations, and UI debugging testable before validating the final ONNX sentence embedding runtime on Windows ARM.
- PyMuPDF failed to install on the Windows ARM environment because no wheel was available and building MuPDF required Visual Studio build tools. The scaffold uses `pypdf` for now and keeps PyMuPDF/layout-aware parsing as a quality upgrade.
- `uvicorn[standard]` also pulled native `httptools`, which required Microsoft C++ Build Tools. The scaffold uses plain `uvicorn` for Windows ARM installability.

## Notebook Reference

Reference notebook:

`X:\AILearning\RAG\RAG_Indexing_+_Retreival.ipynb`

Notebook concepts to translate into the application:

- PDF parsing via page-level documents.
- Chunking with metadata preservation.
- Embeddings.
- Vector store.
- Retrieval.
- Grounded prompt with refusal behavior.
- Citations from metadata.
- Retrieval improvements: multi-query, HyDE, reranking.
- Guardrails: input validation and output groundedness checks.

Important notebook observation:

- A Cohere API key appears hardcoded in the notebook. Do not copy secrets into this app. Use environment variables/config files excluded from Git.

## Hard Rules

1. Keep this `PLAN.md` updated as the source of truth.
2. Before starting a new work session, read this file and `TECH_DETAILS.md` first.
3. Keep architecture decisions explicit in the Decision Log.
4. Do not hardcode API keys, local paths with secrets, or provider credentials.
5. Prefer small, reviewable backend modules over large opaque files.
6. Preserve citations/page metadata through the entire RAG pipeline.
7. Build provider abstractions for online/offline model switching.
8. Do not assume offline model performance until tested on this machine.
9. Favor correctness and groundedness over flashy answers.
10. For major changes, update the Next Steps and Running Log sections.
11. Update `TECH_DETAILS.md` whenever a major library, model, tool, or architecture decision changes.

## Open Decisions

- Backend framework: likely FastAPI, not final yet.
- Frontend framework: likely React/Vite, inspect `X:\Plex` before deciding structure/style.
- Vector store: likely local-first FAISS or Chroma for v1; not final yet.
- PDF parser: decide between PyMuPDF, pypdf, or higher-quality layout parser after testing.
- Embedding model:
  - Online: OpenAI embeddings or equivalent.
  - Offline: likely `bge-small`, `all-MiniLM-L6-v2`, or `nomic-embed-text`.
- Local LLM runtime: likely LM Studio first; confirm installed tooling and model performance.
- Reranker: optional v1. Could use Cohere online or a local reranker later.

## Next Steps

1. Validate backend dependencies and API tests on Windows ARM.
2. Validate frontend install/build.
3. Revisit PDF parsing quality: PyMuPDF with build tools/x64 Python, or another layout-aware parser compatible with Windows ARM.
4. Replace bootstrap hashing embeddings with the planned ONNX local sentence embedding provider or the predetermined Transformers.js fallback.
5. Implement true SSE token streaming from the provider path instead of streaming after full response assembly.
6. Add trace-file persistence for answer/debug records.
7. Add stronger backend tests for parser, storage, retrieval, and API flows.
8. Add citations/page references refinement in the UI.
9. Add provider config for LM Studio-compatible offline mode.

## Decision Log

- 2026-05-31: Repo root moved for future work to `X:\teachingAssistant`.
- 2026-05-31: Decided to maintain `PLAN.md` as durable project memory for future sessions.
- 2026-05-31: Product direction is a book-grounded RAG app with online and offline model modes.
- 2026-05-31: Initial recommendation is online mode first for correctness, with offline-compatible provider abstractions from day one.
- 2026-05-31: GitHub connection requested. Local repo has no remote yet; GitHub CLI is not installed in the current shell; local Git author name/email are not configured yet.
- 2026-05-31: Git author configured locally as `impulse <aman1122singh.as@gmail.com>`.
- 2026-05-31: GitHub repository selected: `https://github.com/impulsive-impulse/teaching_assistant`.
- 2026-05-31: Remote `origin` added and local branch renamed to `main`.
- 2026-05-31: Added `TECH_DETAILS.md` as the engineer-facing syllabus for technical choices, alternatives, bottlenecks, debugging notes, and learning paths.
- 2026-05-31: Began implementation on branch `codex/app-scaffold` with FastAPI and Vite React TypeScript scaffold.
- 2026-05-31: Added a bootstrap local hashing embedding provider to make the first scaffold runnable before ONNX embedding compatibility is validated.
- 2026-05-31: PyMuPDF install failed on Windows ARM due to source build/toolchain requirements; scaffold parser switched to pure-Python `pypdf` while keeping PyMuPDF as a planned quality upgrade.
- 2026-05-31: Replaced `uvicorn[standard]` with plain `uvicorn` after `httptools` required C++ build tools on Windows ARM.
- 2026-05-31: Began code-quality pass to modularize the frontend and add explanatory comments/docstrings across API and RAG service boundaries.

## Running Log

- 2026-05-31: Reviewed the RAG notebook and identified the main pipeline: parse, chunk, embed, store, retrieve, generate, then improve with query rewriting, HyDE, reranking, and guardrails.
- 2026-05-31: Confirmed target machine has 64 GB RAM and Snapdragon X Elite-class hardware. Offline mode is plausible, but local runtime support should be validated.
- 2026-05-31: Created this planning file to preserve decisions across sessions.
- 2026-05-31: Began GitHub setup. Need user confirmation for Git author identity and GitHub repo details before first commit/push.
- 2026-05-31: User provided Git identity and GitHub repository URL for initial push.
- 2026-05-31: Remote already had an initial `README.md`; merged it with local `PLAN.md` history before pushing.
- 2026-05-31: Created the first technical syllabus draft covering the planned frontend, backend, RAG, provider, storage, observability, and testing decisions.
- 2026-05-31: Created initial app scaffold: `apps/api`, `apps/web`, root env/gitignore, and architecture/runbook docs.
- 2026-05-31: Backend dependency validation exposed PyMuPDF Windows ARM packaging friction; documented and replaced scaffold dependency with `pypdf`.
- 2026-05-31: Split the initial monolithic React app into focused hooks and pane components, and documented backend services for reviewability.
