Phase 0: initialized an empty local Git repository, copied the supplied specification unchanged, and created planning, security and acceptance documents. Git, Docker and Ollama executables were detected; daemon availability was not verified. Configured a project-only Python 3.13.5 virtual environment. No application tests or benchmarks yet. Next: verify dependency metadata and build synthetic knowledge ingestion.

Phase 1 checkpoint: knowledge.py ingests synthetic Markdown with versioned content hashes and keyword citations. The VPN CLI smoke test returned vpn.md@v1. One unittest passed (incremental ingest, latest-version search and abstention) after permitting temporary-directory access. PyPI metadata for Streamlit requires Python >=3.11; compatibility of the full stack remains unverified. Next: expand runbooks and implement licensed-source inventory, richer ingestion and relational migrations before semantic retrieval.

## Verified local checkpoint
- Reproduced a false VPN match for a cafeteria question. Replaced full-table word overlap with current-version SQLite FTS5/BM25 and stop-word filtering. Added transactional refresh, withdrawn-document handling and 11 original synthetic runbooks. Markdown, text, visible HTML and text PDF readers are implemented; PDF extraction has not yet been integration-tested.
- Implemented the shared SQLAlchemy ticket store, anonymous bearer sessions, owner checks, idempotent creation/resolution, event history, FastAPI routes, and Streamlit support chat/ticket views. These are offline demo entry points, not production authentication.
- Installed dependencies into the project venv. pip check passed. Six unittest methods passed including FastAPI TestClient and Streamlit AppTest; corrected the UI test form submission and Windows database-handle cleanup before the passing run.
- Downloaded two pinned Parquet files outside Git. Trained a TF-IDF/logistic baseline after excluding 245 similar training rows. Macro-F1 0.475 on 657 test tickets, below target. Per-class scores and confusion matrix in artifacts/baseline.json; EOL has zero F1. Investigate class imbalance on a training-only validation split rather than tuning on test results.
- Not phase-complete: reviewed three dataset candidates but have not completed vendor per-document licensing, dense retrieval, model comparison, migrations, full workflow, security/evaluation targets or publication preparation. Next: integrate workflow routing, then compare retrieval and classifier alternatives. Nothing published.

### Controlled workflow checkpoint
- Chat now uses a LangGraph router with exactly one terminal action per request: search a current runbook or read a fictional service status. No model-generated action can modify infrastructure. Streamlit retains the topic for short status follow-ups within the current session; durable workflow checkpoints and approvals remain pending.
- Seven unittest methods passed in the isolated environment after integrating the graph. Next: durable conversations and human approval for escalations; retrieval remains lexical, not semantic.

### Durable conversations and requester approvals
- Added owner-scoped chat turns and ticket escalation records alongside existing tables, preserving legacy tickets. Streamlit loads the transcript from the shared database. Authenticated API clients can restore topic/history after restarting the server by retaining their original bearer token.
- Escalation requests persist a proposed team without routing the ticket. An explicit authenticated requester decision gates the transition; duplicate decisions do not duplicate events. Resolving a ticket cancels pending approval. This is requester consent, not supervisor RBAC.
- Pre-change: 7/7 isolated unittest methods passed. Post-change: 9/9 passed, including restart/replay, separation of users, premature decisions and owner-approved routing. Modified tickets.py, support.py, api.py, Home.py and API integration tests.
- Limitations: one conversation per principal; a new anonymous browser session does not recover the old identity. Next: versioned database migrations with legacy adoption, then retrieval and provider integration.

### Database migration milestone
- Startup now uses a transactional Alembic upgrade shared by both entry points. The first frozen revision creates missing tables, checks the mapped schema, and adopts populated legacy tables without resetting them. SQLite foreign keys are enabled outside a transaction on every service connection.
- 10/10 unittest methods passed in the isolated venv, including two successive upgrades of a populated pre-chat database. PostgreSQL live validation is still pending. Files: database.py, migrations/, tickets.py, tests/test_migrations.py.
- Local Ollama already serves a 768-dimensional embedding for a smoke query with nomic-embed-text. Next: index versioned chunks and benchmark local semantic lookup against lexical retrieval.
