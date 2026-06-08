# Technical Details Syllabus

This file explains the major technical decisions for the book-grounded RAG app. Treat it as a syllabus for learning the stack and as onboarding material for future engineering sessions.

Update this file whenever a major implementation decision changes. `PLAN.md` should record the decision summary; this file should explain the technical reasoning, alternatives, risks, debugging notes, and learning path.

## 1. Product Architecture: Local-Private Single-Book RAG Workbench

### What it is

The app is a local-first workbench for asking questions about one uploaded book/PDF at a time. The book is parsed, chunked, embedded, indexed, and queried through a Retrieval-Augmented Generation pipeline.

The core flow is:

```text
PDF upload
  -> parse pages/blocks
  -> create chunks with metadata
  -> create local embeddings
  -> build local search index
  -> retrieve relevant chunks per question
  -> send retrieved context to an LLM
  -> stream grounded answer with citations
```

### Why we chose it

- It directly matches the user goal: drop a book, ask questions, get grounded answers.
- Single-book v1 keeps scope controlled while still exercising the real RAG architecture.
- Local-private indexing keeps full book content on the user's machine.
- A workbench UI makes the system inspectable: user can see answer, citations, retrieval details, and indexing state.

### Alternatives considered

- **Library mode:** multiple books and cross-book search from day one. Better long-term, but more storage, UX, and retrieval complexity.
- **Research workspace:** books, notes, saved conversations, and cross-document synthesis. Powerful, but too broad for v1.
- **Cloud-first app:** easier shared access, but conflicts with local privacy and offline ambitions.

### Bottlenecks and risks

- Large PDFs make indexing slow unless indexing is backgrounded.
- Bad PDF text extraction can poison the entire RAG pipeline.
- The user may expect answers across multiple books later; design storage so multi-book support is not blocked.

### Debugging notes

- Always debug RAG failures stage by stage: parse quality, chunk boundaries, embedding output, retrieved chunks, packed context, prompt, final answer.
- A bad answer is often a retrieval or parsing failure, not an LLM failure.
- Persist debug traces per answer so failures can be replayed.

### Learning path

1. Understand the offline vs online split in RAG.
2. Learn the difference between indexing-time work and query-time work.
3. Study why citations require metadata preservation from parsing through generation.

## 2. Frontend: Vite React TypeScript, Fluent UI Inspired Design, SSE Streaming

### What it is

The frontend will be a Vite React TypeScript app. The UI style should be inspired by Microsoft Planner/Plex: dense, quiet, work-focused, accessible, and suitable for repeated use.

Planned layout:

```text
Left rail: books / upload / indexing status
Center: chat and question input
Right pane: source snippets, citations, debug trace
```

Server-Sent Events will stream answer text from the backend into the chat UI.

### Why we chose it

- Vite is simpler and faster to scaffold than a large webpack monorepo.
- React TypeScript matches the Plex reference app style and provides type-safe UI contracts.
- Fluent UI aligns with the Microsoft-style work app target without copying Plex internals.
- SSE is simpler than WebSocket for one-way answer streaming.

### Alternatives considered

- **Next.js:** strong framework, but SSR and routing conventions are unnecessary for a local workbench v1.
- **Plex-like monorepo:** matches the reference app structurally, but would import too much complexity too early.
- **Tailwind/headless UI:** fast custom styling, but less aligned with Fluent-style controls and accessibility patterns.
- **Blocking responses:** simpler API, but weaker UX for long model generations.
- **WebSocket streaming:** flexible, but more complex than needed for one-way answer updates.

### Bottlenecks and risks

- Streaming UI needs careful state handling: pending answer, final citations, errors, cancellation.
- Debug panels can overwhelm the main chat experience if not collapsible.
- Fluent UI package choice matters: v8 and v9 differ. Prefer a modern, consistent Fluent UI choice during implementation.

### Debugging notes

- Log each SSE event type in development: `answer_delta`, `citation`, `trace`, `done`, `error`.
- Keep frontend API types close to backend Pydantic schemas.
- Test slow indexing and slow streaming states, not only happy paths.

### Learning path

1. Vite app structure and environment variables.
2. React state for async jobs and streaming responses.
3. Fluent UI layout primitives, buttons, panels, lists, and accessibility conventions.
4. SSE client handling with `EventSource` or fetch streaming.

## 3. Backend: FastAPI, Pydantic, REST + SSE

### What it is

FastAPI will expose the backend API. Pydantic models will define request/response schemas, job states, citations, chunks, retrieval traces, and provider configuration.

REST endpoints handle uploads, book metadata, job status, and blocking debug queries. SSE handles streamed answers.

### Why we chose it

- Python has the strongest ecosystem for PDF parsing, embeddings, indexing, and RAG experimentation.
- FastAPI is readable, typed, and generates OpenAPI docs automatically.
- Pydantic makes schema validation explicit and reviewable.
- REST + SSE keeps the API simple and debuggable.

### Alternatives considered

- **Node backend:** one language with frontend, but weaker Python ML/PDF ecosystem.
- **Django:** batteries included, but heavier than needed for a local workbench.
- **WebSocket API:** useful for bidirectional collaboration, but not necessary for v1 answer streaming.
- **LangServe/LangChain server:** quick for demos, but may hide the pipeline we want to understand and debug.

### Bottlenecks and risks

- Background jobs must not block the web request thread.
- Long-running indexing needs progress reporting and failure recovery.
- Python dependency compatibility on Windows ARM must be validated early.
- Avoid optional native speedups until they are proven compatible. For example, the scaffold uses plain `uvicorn` instead of `uvicorn[standard]` because `httptools` required C++ build tools on this machine.

### Debugging notes

- Use clear job states: `queued`, `parsing`, `chunking`, `embedding`, `indexing`, `ready`, `failed`.
- Log elapsed time per stage.
- Return actionable errors to UI while storing full technical details in traces/logs.

### Learning path

1. FastAPI routing, dependencies, and lifespan hooks.
2. Pydantic models and validation.
3. File upload handling.
4. SSE response streaming.
5. Background task patterns and durable job state.

## 4. PDF Parsing: PyMuPDF Blocks, Scanned-PDF Detection, OCR Deferred

### What it is

PyMuPDF extracts text and layout information from PDFs. The planned higher-quality parser should operate page by page and prefer block-level extraction so metadata can include page numbers and, when available, block coordinates.

The first scaffold uses `pypdf` instead because PyMuPDF failed to install on the Windows ARM environment without a local C/C++ build toolchain. This is an implementation constraint, not a quality preference.

For scanned/image-only PDFs, v1 should detect low extracted text and explain that OCR is needed.

### Why we chose it

- PyMuPDF remains the preferred quality target because it is fast and widely used for PDF text extraction.
- Page/block metadata supports citations and source snippet display.
- It is a good middle ground between simple text extraction and heavy layout/OCR systems.
- `pypdf` is currently used to keep the scaffold installable and runnable on Windows ARM.
- Deferring OCR keeps v1 focused and avoids dependency bloat.

### Alternatives considered

- **pypdf:** simpler and pure Python, but weaker for layout/block metadata. This is the current scaffold parser.
- **pdfplumber:** useful for tables and layout inspection, but can be slower.
- **Unstructured/Docling:** more ambitious layout pipelines, but heavier dependencies and slower setup.
- **OCR with Tesseract/EasyOCR/PaddleOCR:** needed for scanned books, but much slower and more operationally complex.

### Bottlenecks and risks

- PDFs are not uniform; headers, footers, columns, footnotes, and page artifacts can pollute chunks.
- Some books contain tables, formulas, or code blocks that plain text extraction may damage.
- Scanned PDFs may produce almost no text unless OCR is added.
- PyMuPDF may require a compatible wheel or local Visual Studio build tools on Windows ARM.
- `pypdf` extraction quality may be weaker, especially for complex layouts.

### Debugging notes

- Inspect extracted text before chunking.
- Store page-level parse stats: character count, block count, empty pages.
- Flag suspicious PDFs when many pages have very low text density.
- Keep raw extracted page text so parsing bugs can be investigated without re-uploading.
- If citations feel vague or chunks contain broken order, compare `pypdf` output against a layout-aware parser.

### Learning path

1. PDF text vs visual layout concepts.
2. PyMuPDF page APIs and block extraction.
3. Common PDF extraction failures.
4. OCR pipeline basics for future v2.

## 5. Chunking: Hierarchical Parent/Child Chunks

### What it is

Hierarchical chunking separates search precision from answer context.

- **Child chunks:** smaller pieces used for retrieval.
- **Parent chunks/windows:** larger sections used as context once a child match is found.

The retrieval system searches child chunks, then expands selected hits to their parent context for answer generation.

### Why we chose it

- Small chunks retrieve more precisely.
- Larger parent windows give the LLM enough context to answer coherently.
- It improves over flat chunking without requiring expensive semantic chunking in v1.
- It keeps citations tied to page and section metadata.

### Alternatives considered

- **Flat chunks:** simpler, but can either be too small for answers or too large for precise retrieval.
- **Semantic chunking:** splits by meaning using embeddings or sentence models; useful but slower and harder to debug.
- **Markdown/header chunking:** excellent for structured docs, but books may not have clean markdown-like headings after PDF extraction.
- **Layout-aware chunking:** stronger for textbooks and papers, but depends on higher-quality layout parsing.

### Bottlenecks and risks

- Poor chunk boundaries cause answer drift or missing context.
- Too much overlap increases embedding cost and duplicate retrieval.
- Parent windows can overpack the prompt if not deduplicated and budgeted.

### Debugging notes

- Show chunk boundaries in the debug panel.
- Track `parent_id`, page ranges, token estimates, and source text.
- When an answer misses information, inspect whether the right child chunk was retrieved and whether the parent expansion contained the needed text.

### Learning path

1. Chunk size and overlap tradeoffs.
2. Parent document retriever pattern.
3. Context window budgeting.
4. Citation metadata propagation.

## 6. Embeddings: Local-First, ONNX Runtime ARM Considerations, Fallbacks

### What it is

Embeddings convert text chunks and user queries into vectors. Similar meanings should land near each other in vector space. Retrieval uses these vectors to find relevant chunks.

V1 should use local embeddings so full book content remains on the machine during indexing.

The first runnable scaffold uses a deterministic local hashing embedding provider. This is a bootstrap provider: it keeps the RAG loop local and testable before the final ONNX sentence embedding runtime is validated on Windows ARM.

### Why we chose it

- Local embeddings preserve privacy: full book text is not sent to an API during indexing.
- Embedding models are smaller than LLMs and realistic on the user's hardware.
- The user's 64 GB RAM is enough for local indexing experiments.
- Keeping embeddings local still allows online GPT-4o for final answers using only retrieved snippets.
- The bootstrap hashing provider makes upload, parsing, chunking, retrieval, citations, and UI debugging runnable without waiting on model-runtime setup.

### Alternatives considered

- **OpenAI embeddings:** high quality and easy, but sends every chunk to OpenAI during indexing.
- **SentenceTransformers/PyTorch:** common and high quality, but Windows ARM/PyTorch compatibility may be rough.
- **Transformers.js:** useful fallback through Node/ONNX; keeps embeddings local, but adds cross-runtime complexity.
- **nomic-embed-text via local model server:** good if local runtime supports it, but depends on LM Studio/Ollama availability.
- **Hashing embeddings:** deterministic and dependency-light, useful as a bootstrap/debug baseline, but much weaker semantically than a real embedding model.

### Bottlenecks and risks

- Windows ARM compatibility is the main unknown.
- ONNX Runtime CPU should be tested before committing deeply.
- Model choice affects retrieval quality more than many UI decisions.
- Embedding all chunks in a large book can take noticeable time.
- Hashing embeddings can miss semantic paraphrases. Treat them as scaffolding, not the final RAG quality target.

### Debugging notes

- Record embedding model name, vector dimension, normalization, and batch size.
- Check that query and document embeddings use the same model.
- Store embeddings with version metadata so indexes can be rebuilt when the model changes.
- Build a tiny known-answer retrieval test before testing full books.
- If retrieval works for exact terms but fails for paraphrases, suspect the bootstrap hashing provider first.

### Learning path

1. What embeddings are and how cosine similarity works.
2. Difference between embedding models and chat/LLM models.
3. ONNX Runtime basics.
4. Local embedding model evaluation.
5. Re-indexing strategy when embedding models change.

## 7. Vector/Search: SQLite, NumPy Exact Cosine, BM25, Hybrid Scoring

### What it is

V1 uses a local search layer:

- SQLite stores book, page, chunk, job, citation, chat, and trace metadata.
- NumPy stores/loads embeddings and computes exact cosine similarity.
- BM25 provides keyword search.
- Hybrid retrieval combines vector and BM25 rankings.

### Why we chose it

- SQLite is transparent, inspectable, and local.
- NumPy exact search is enough for a single book v1 and avoids FAISS setup risk on Windows ARM.
- BM25 catches exact terms, names, acronyms, formulas, and rare words that vector search may miss.
- Hybrid retrieval is a state-of-the-art practical baseline for RAG.

### Alternatives considered

- **FAISS:** very fast and common, but binary/package compatibility on Windows ARM may be a bottleneck.
- **Chroma:** convenient local vector DB, but adds another abstraction and dependency.
- **Qdrant:** excellent production vector DB, but requires a service or embedded setup.
- **Vector-only retrieval:** simpler, but weaker on exact-match questions.
- **Reranking:** improves quality, but adds latency, cost, and another model/dependency.

### Bottlenecks and risks

- Exact cosine search is linear over chunks. Fine for v1 single books, but may need ANN later.
- Hybrid score tuning can be subtle.
- BM25 tokenization quality affects exact retrieval.
- Large embeddings can increase disk size and memory use.

### Debugging notes

- In the debug panel, show vector score, BM25 score, combined score, and rank.
- Keep retrieval deterministic for the same query and index.
- Test with questions that require exact names and questions that require semantic paraphrase.
- If retrieval fails, compare vector-only, BM25-only, and hybrid results.

### Learning path

1. SQLite schema and indexing basics.
2. Cosine similarity and vector normalization.
3. BM25 ranking.
4. Hybrid search and rank fusion.
5. When to move from exact search to ANN/vector DBs.

## 8. LLM Provider: OpenAI Responses API, GPT-4o, LM Studio-Compatible Offline Abstraction

### What it is

The LLM provider generates the final answer from the retrieved context and user question.

V1 uses OpenAI's Responses API with GPT-4o for online mode. The provider interface should also support an OpenAI-compatible local server later, with LM Studio as the first offline target.

### Why we chose it

- The user explicitly chose GPT-4o as the online default.
- GPT-4o is a capable general-purpose model with streaming support.
- The Responses API is the current recommended OpenAI API shape for new text-generation projects.
- An OpenAI-compatible provider boundary makes LM Studio integration easier later.

### Alternatives considered

- **GPT-5-family default:** likely current best default from docs, but user chose GPT-4o for v1 familiarity.
- **GPT-4o mini:** cheaper and faster, but potentially weaker for nuanced book QA.
- **Chat Completions API:** familiar, but less aligned with current Responses API guidance.
- **Ollama local provider:** popular, but not installed and Snapdragon/Windows ARM support must be validated.
- **LM Studio first:** useful for offline mode, but online path is the quality baseline.

### Bottlenecks and risks

- Online mode sends retrieved snippets to OpenAI, though not the entire book.
- Model output can still hallucinate if retrieval or prompting is poor.
- Streaming and final citation metadata must stay coordinated.
- Costs depend on retrieved context size and answer length.

### Debugging notes

- Log model name, prompt token estimate, retrieved citation IDs, and response latency.
- Store prompt previews in debug traces, but never store secrets.
- Compare answer quality with and without specific chunks to isolate retrieval vs generation issues.
- Keep refusal behavior explicit in prompts.

### Learning path

1. OpenAI Responses API request/streaming model.
2. Prompt structure for grounded RAG.
3. Provider abstraction design.
4. OpenAI-compatible local APIs.
5. Cost and token budgeting.

## 9. Agent Layer: Deterministic Retrieval Orchestrator

### What it is

The agent layer in v1 is not an autonomous agent. It is a deterministic orchestrator that controls:

- query normalization
- retrieval strategy
- context expansion
- context packing
- prompt construction
- answer generation
- debug trace creation

### Why we chose it

- It is easier to inspect and debug than a free-form agent loop.
- It keeps v1 reliable and teachable.
- It still creates a clean place to add query rewriting, HyDE, reranking, or self-checking later.

### Alternatives considered

- **Tool-using agent:** lets the model call retrieval tools, but makes behavior less deterministic.
- **Full agentic loop:** planning, retries, critique, and correction; powerful but harder to test and reason about.
- **No agent layer:** simpler, but orchestration logic would be scattered across endpoints.

### Bottlenecks and risks

- Deterministic orchestration may be less flexible for complex multi-hop questions.
- If the orchestrator hides too much in one function, it becomes hard to debug.
- Later agent features should not compromise citation grounding.

### Debugging notes

- Keep each orchestration step separately logged.
- Make retrieval inputs and outputs visible.
- Prefer explicit strategy objects/functions over hidden magic.

### Learning path

1. Difference between RAG pipeline and agentic RAG.
2. Query rewriting, HyDE, and reranking.
3. Tool-calling agents and when they help.
4. Evaluation of deterministic vs agentic systems.

## 10. Storage: Local Persistence for Books, Chunks, Embeddings, Chats, Traces

### What it is

The app persists local data so a user can reopen books without re-indexing.

Planned persisted data:

- uploaded PDFs
- extracted page text
- chunks and parent windows
- embeddings
- search/index metadata
- chat sessions
- citations
- debug traces

### Why we chose it

- Re-indexing large books every session would be frustrating.
- Local persistence supports privacy and offline use.
- SQLite plus filesystem artifacts are easy to inspect and back up.
- Debug traces help the user learn and help future sessions diagnose issues.

### Alternatives considered

- **Ephemeral sessions:** simpler, but bad for large books.
- **Cloud storage:** useful later, but conflicts with local-private v1.
- **Single SQLite blob store:** possible, but large PDFs/embeddings are often easier as files with DB references.

### Bottlenecks and risks

- Data directories can grow quickly with embeddings and traces.
- Schema changes need migrations once the app matures.
- Users need a clear delete/reset story.

### Debugging notes

- Store version metadata: schema version, parser version, embedding model, chunking config.
- Keep paths relative to the app data root where possible.
- Provide a future "rebuild index" path when chunking or embedding settings change.

### Learning path

1. SQLite schema design.
2. Filesystem artifact management.
3. Schema migrations.
4. Local data privacy and cleanup UX.

## 11. Observability: Structured Logs and Trace Files

### What it is

Observability means the app should explain what it did. For this project, that means structured backend logs and persisted per-answer trace files.

Trace files should capture:

- request ID
- book ID
- query
- active provider/model
- retrieval results and scores
- selected context
- prompt preview
- answer metadata
- stage timings
- errors, if any

### Why we chose it

- RAG failures are multi-stage and need evidence.
- The user wants to learn and review the backend.
- Debug traces make future improvements measurable.
- Structured logs make performance bottlenecks visible.

### Alternatives considered

- **Simple console logs:** easy, but hard to query and correlate.
- **Metrics dashboard:** powerful, but too heavy for v1.
- **External observability service:** unnecessary for local-private v1.

### Bottlenecks and risks

- Logging too much can expose private book content in places users do not expect.
- Prompt previews and trace files need local-only treatment.
- Large traces can use disk space.

### Debugging notes

- Use request/job IDs everywhere.
- Measure parse, chunk, embed, retrieve, context pack, and generate separately.
- Keep debug traces optically clear enough to read without special tools.

### Learning path

1. Structured logging patterns.
2. Request correlation IDs.
3. Latency instrumentation.
4. Privacy-aware debug traces.

## 12. Testing: Backend-Heavy Tests and Later UI Smoke Coverage

### What it is

Testing should focus first on the backend because RAG correctness depends on parse, chunk, retrieval, citations, and provider boundaries.

V1 test focus:

- parser tests
- chunking tests
- storage tests
- retrieval tests
- prompt/context packing tests
- API tests
- limited frontend smoke tests

### Why we chose it

- The highest-risk logic is backend/RAG logic.
- Backend tests are faster and more deterministic than full UI tests.
- UI smoke tests can verify the critical flow once contracts stabilize.

### Alternatives considered

- **Manual-first testing:** faster initially, but risky for a complex RAG pipeline.
- **Full-stack heavy testing from day one:** high confidence, but may slow early iteration.
- **Frontend-heavy tests:** less valuable until backend contracts are stable.

### Bottlenecks and risks

- Real LLM calls are nondeterministic and expensive; tests should mock providers.
- PDF fixtures must be small and legal to commit.
- Retrieval tests need carefully designed expected examples.

### Debugging notes

- Use tiny fixture PDFs for parser/chunker tests.
- Use fake embedding providers for deterministic retrieval unit tests.
- Keep integration tests separate from provider/API-key tests.
- Add manual acceptance scripts for real model testing.

### Learning path

1. pytest and FastAPI TestClient.
2. Test doubles for embeddings and LLM providers.
3. Golden retrieval fixtures.
4. Playwright smoke testing for upload/chat flows.

## 13. Maintenance Rules for This Syllabus

### What to update

Update this file when:

- a library choice changes
- a model/provider choice changes
- a new architecture pattern is introduced
- a bottleneck is discovered
- a planned fallback becomes the actual implementation
- a future enhancement graduates into v1 scope

### How to update

- Keep `PLAN.md` concise and decision-oriented.
- Keep `TECH_DETAILS.md` explanatory and educational.
- Add alternatives and tradeoffs when a decision matters.
- Avoid secrets, API keys, private tokens, or credentials.
- Label speculative future ideas clearly as future ideas.

### Minimum standard for each technical decision

Each significant decision should answer:

1. What is it?
2. Why did we choose it?
3. What alternatives did we reject?
4. What can go wrong?
5. How do we debug it?
6. What should the user learn next?
