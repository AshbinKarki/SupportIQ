# SupportIQ

An in-development enterprise IT support copilot portfolio project. The first milestone is an offline, evidence-backed support experience using fictional IT records. See [progress](PROGRESS.md) for verified capabilities and [project specification](PROJECT_SPEC.md) for the full intended scope. No public demo has been deployed.

## Run the local checkpoint (Windows, Python 3.13)

From the repository root:

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.lock
.\.venv\Scripts\python -m streamlit run Home.py
~~~

Support chat searches 12 fictional runbooks and quotes the best lexical match. It is not an LLM. My tickets creates and resolves persistent tickets with session-specific history; refreshing into a new session does not recover a previous anonymous identity. Use fictional text only. The API runs separately with the same service layer:

~~~powershell
.\.venv\Scripts\python -m uvicorn api:app
~~~

Open http://127.0.0.1:8000/docs. POST /sessions returns a bearer token for ticket operations. Both interfaces default to local SQLite. Set DATABASE_URL for the ticket store or SUPPORTIQ_KB_PATH for the knowledge index. Remote databases have not been validated.

### Verification and training

~~~powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python scripts/acquire_tickets.py
.\.venv\Scripts\python ml/train_baseline.py
~~~

See [data provenance](data/SOURCES.md) and [measured baseline](artifacts/baseline.json). Training excludes examples similar to held-out tickets (character n-gram cosine ≥0.90); all 657 original test tickets remain. The first TF-IDF/logistic regression model scored 0.475 macro-F1 against the 0.85 target. It is not used to automate routing. No model weights, raw tickets, or API secrets are included.

Chat also supports fictional service status checks (try “Is VPN down?” then “What is its status now?”). LangGraph routes a turn to a read-only diagnostic or knowledge lookup and terminates. POST /support/turn exposes single-turn routing through the API.

Authenticated chat uses GET/POST /conversation/turns. Supply a unique request_id with each new question; replay the same payload to recover its original answer. My tickets also supports requesting escalation and explicitly approving or declining the proposed team. Requesting alone does not change ticket status.
