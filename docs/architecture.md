# Architecture

The app is a local-private RAG workbench. The first implementation intentionally keeps the moving parts visible and debuggable.

## Data Flow

```text
PDF upload
  -> FastAPI saves PDF locally
  -> background indexing job parses pages with pypdf in the scaffold
  -> chunker creates page child chunks with citation metadata
  -> chunks are stored in SQLite
  -> question endpoint loads chunks
  -> hybrid retriever ranks chunks
  -> provider generates grounded answer
  -> UI shows answer, citations, and debug trace
```

## Scaffold Note

The first scaffold uses `pypdf` for PDF text extraction because PyMuPDF attempted a source build on Windows ARM and failed without Visual Studio build tools. PyMuPDF or another layout-aware parser remains the planned quality upgrade.

The first scaffold also uses a deterministic local hashing embedding provider. This keeps the app runnable without sending book text to an API and without blocking on Windows ARM model runtime setup. It is a bootstrap provider, not the final semantic embedding model.

The planned production local embedding path remains ONNX-based sentence embeddings, with a Transformers.js sidecar as the predetermined fallback if Python ONNX compatibility is poor on this machine.
