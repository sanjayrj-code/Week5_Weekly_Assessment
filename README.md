# Week 5 Weekly Assessment — RAG + Enterprise Data

## 1. Project Overview

This project implements an Enterprise Retrieval-Augmented Generation (RAG) application that processes multiple document formats, retrieves relevant information using hybrid search, connects to structured enterprise data, and applies security controls.

The application demonstrates document ingestion, incremental updates, hybrid retrieval, SQL integration, role-based access control, and RAG evaluation.

## 2. Technology Stack

- Python 3.12
- FastAPI
- LangChain
- ChromaDB
- Sentence Transformers
- BM25
- Reciprocal Rank Fusion (RRF)
- Cross-Encoder Reranking
- SQLite
- PyMuPDF
- Tesseract OCR
- RAGAS
- pytest

## 3. Project Tasks and Features

### Task 1: Multi-Format Document Ingestion

- PDF document ingestion.
- OCR fallback for scanned PDFs.
- DOCX document processing.
- Excel ingestion with multiple worksheets.
- Unified document loader.
- Document metadata management.
- SHA-256 document hashing.
- Incremental ingestion to skip unchanged documents and detect modified documents.
- FastAPI endpoint for background ingestion.

### Task 2: Hybrid Retrieval

- BM25 keyword-based retrieval.
- Vector similarity search.
- Reciprocal Rank Fusion (RRF).
- Cross-encoder reranking.
- Retrieval evaluation using 10 test questions.
- Comparison of BM25, vector, hybrid, and reranked retrieval.

### Task 3: Enterprise SQL and Security

- SQLite employee database.
- Employee leave-balance lookup.
- Department employee-count queries.
- Parameterized SQL queries.
- Read-only SQL execution.
- Query routing between RAG, SQL, and combined retrieval.
- Role-based document access control.
- Protection against destructive SQL operations.

### Task 4: Evaluation and Reporting

- Golden dataset containing 15 questions.
- Answerable and unanswerable question testing.
- RAGAS evaluation workflow.
- Experiment logging.
- Retrieval failure analysis.
- Client summary report.

**Evaluation limitation:** RAGAS scoring was attempted, but the API provider returned an insufficient-credit error. Final RAGAS scores are recorded as unavailable rather than reported as successful measurements.

## 4. Project Structure

```text
Week5_Weekly_Assessment/
│
├── data/
│   ├── documents/
│   ├── excel/
│   ├── golden/
│   ├── pdfs/
│   └── enterprise.db
│
├── reports/
│   ├── client_summary.md
│   └── connector_design.md
│
├── results/
│   ├── document_hashes.json
│   ├── indexed_chunks.json
│   ├── task2/
│   ├── task3/
│   └── task4/
│
├── src/
│   ├── evaluation/
│   ├── ingestion/
│   ├── retrieval/
│   ├── security/
│   ├── config.py
│   └── main.py
│
├── tests/
├── .env
├── .gitignore
├── README.md
└── requirements.txt
```

## 5. Installation and Setup

Create a Python virtual environment:

```powershell
py -3.12 -m venv .venv312
```

Activate the environment:

```powershell
.\.venv312\Scripts\Activate.ps1
```

Install dependencies:

```powershell
pip install -r requirements.txt
```

Configure the API key in a local `.env` file.

Do not commit the `.env` file or expose API credentials.

## 6. Run the Application

Start the FastAPI application:

```powershell
uvicorn src.main:app --reload
```

Open the API documentation:

http://127.0.0.1:8000/docs

The API provides document ingestion and ingestion-status endpoints.

## 7. Run Automated Tests

Execute the complete test suite:

```powershell
pytest -v
```

### Test Results

**18 tests passed.**

- 4 document loader tests.
- 3 incremental ingestion tests.
- 11 SQL and security tests.

The tests validate document loading, OCR, incremental ingestion, SQL safety, query routing, and role-based access control.

## 8. Security Considerations

- API credentials are stored in `.env`.
- `.env` and `.venv312/` are excluded from Git.
- SQL queries use parameterized inputs.
- Database connections use read-only access for query tools.
- Destructive SQL statements are blocked.
- Document retrieval enforces role-based access restrictions.

## 9. Conclusion

This project demonstrates an end-to-end enterprise RAG workflow integrating unstructured documents, structured enterprise data, hybrid retrieval, reranking, and security controls.

The implementation includes automated tests, experiment results, and client-facing documentation.