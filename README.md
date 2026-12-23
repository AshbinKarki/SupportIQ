# SupportIQ

SupportIQ helps a requester find a cited IT procedure, check a simulated outage, or open a ticket without losing the conversation. It addresses a common service-desk problem: advice, incident history and approval decisions often live in different places. Here they share one workflow, but an answer from a model cannot approve or assign a ticket.

**[Try the public SupportIQ demo](https://supportab.streamlit.app/)** or run it locally without an inference account. Ask “What should I do about unexpected MFA prompts?” to see a cited answer. Use fictional tickets only: the hosted demo uses temporary storage. See the [deployment guide](docs/DEPLOYMENT.md) for its configuration and limits.

![Support chat displaying a response and its runbook citation](docs/images/support-chat.png)

~~~mermaid
flowchart LR
    UI[Streamlit or FastAPI] --> S[Shared services]
    S --> G[LangGraph]
    G --> R[Versioned retrieval and evidence selection]
    G --> D[Simulated diagnostics]
    S --> T[Validated ticket tools]
    T --> DB[(PostgreSQL or SQLite)]
    H[Requester approval] --> DB
~~~

[Architecture and trust boundaries](ARCHITECTURE.md) · [Security](SECURITY.md) · [Scope](PROJECT_SPEC.md) · [Verified milestones](PROGRESS.md)

## Run locally (Windows, Python 3.13)

From the repository root:

~~~powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements.lock
.\.venv\Scripts\python -m streamlit run Home.py
~~~

By default, support chat searches 12 fictional runbooks and quotes the best lexical match without invoking an LLM. My tickets creates and resolves persistent tickets with session-specific history; starting a new anonymous session does not recover a previous identity. Use fictional text only. The API runs separately with the same service layer:

~~~powershell
.\.venv\Scripts\python -m uvicorn api:app
~~~

Open http://127.0.0.1:8000/docs for interactive API documentation. POST /sessions returns a bearer token for ticket operations. Both interfaces default to local SQLite. Set DATABASE_URL for the ticket store or SUPPORTIQ_KB_PATH for the knowledge index. PostgreSQL 16 has been tested locally; managed hosting has not. See [.env.example](.env.example) for settings to export in the process environment.

### Verification and training

~~~powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python scripts/acquire_tickets.py
.\.venv\Scripts\python ml/train_baseline.py
~~~

See [data provenance](data/SOURCES.md) and [measured baseline](artifacts/baseline.json). Training excludes examples similar to held-out tickets (character n-gram cosine ≥0.90); all 657 original test tickets remain. The first TF-IDF/logistic regression model scored 0.475 macro-F1 against the 0.85 target. It is not used to automate routing. No model weights, raw tickets, or API secrets are included.

Chat also supports fictional service status checks (try “Is VPN down?” then “What is its status now?”). LangGraph routes a turn to a read-only diagnostic or knowledge lookup and terminates. POST /support/turn exposes single-turn routing through the API.

Authenticated chat uses GET/POST /conversation/turns. Supply a unique request_id with each new question; replay the same payload to recover its original answer. My tickets also supports requesting escalation and explicitly approving or declining the proposed team. Requesting alone does not change ticket status.

## Local retrieval and providers

The default remains deterministic lexical retrieval with no network dependency. For local semantic search, set SUPPORTIQ_RETRIEVAL to dense, hybrid or rerank and SUPPORTIQ_EMBED_MODEL to an installed Ollama embedding model. Tested with nomic-embed-text:latest. For rerank, run scripts/acquire_reranker.ps1 to fetch the pinned [Apache-2.0 cross encoder](https://huggingface.co/cross-encoder/ms-marco-MiniLM-L6-v2). The exact cosine index is appropriate for this small corpus; production-scale ANN search is not validated. To reproduce [the four-way retrieval probe](artifacts/retrieval.json), run python -m evaluation.retrieval after configuring the embedding model and downloading the reranker.

Set SUPPORTIQ_PROVIDER=ollama and SUPPORTIQ_CHAT_MODEL to an installed instruction model to enable evidence selection. Tested qwen2.5:0.5b on CPU. An invalid response or unavailable provider is explicitly labeled, and source text remains available. For the optional Groq adapter use SUPPORTIQ_PROVIDER=groq, a free-tier model ID and GROQ_API_KEY in the process environment only. [Groq free-plan rate limits](https://console.groq.com/docs/rate-limits) vary by model and organization. No paid fallback; no hosted credential used in verification. Use fictional inputs only. Extraction uses a validated complete JSON response rather than streaming partial JSON to the UI.

The sidebar also exposes knowledge browsing, owner-scoped support analytics, the measured ML and retrieval reports, project overview, and system architecture. Priority comes from the requester's reported impact, **not** an ML confidence score. If the locally trained baseline is absent, new tickets remain unclassified.

## Containerized local demo

On a free local Docker installation, set SUPPORTIQ_DB_PASSWORD to a fresh alphanumeric password in your terminal environment. Run docker compose up --build from the repository root, then visit http://localhost:8501 (desk) or http://localhost:8000/docs (API). Both services share a project PostgreSQL volume. docker compose stop stops the local services without deleting data. No external host, account, or paid service is necessary. The image excludes training records, model weights, SQLite databases and local secrets; category suggestions are unavailable unless a trusted local model is supplied.

### Evaluation commands

Run python -m evaluation.contracts for the 168 combinations of ticket lifecycle state, principal and action; python -m evaluation.workflows for 36 diagnostic, follow-up and source-grounding checks. [Contract results](artifacts/contracts.json) and [workflow results](artifacts/workflow.json) contain individual expectations, outcomes and timings. These are scripted cases, not independent employee incidents. An additional 28 retrieval queries are compared across four modes; do not count reruns as new scenarios.

Authenticated POST /tools/{name} dispatches a closed set of validated IT tools; GET /tool-runs returns only the current principal's recent execution metadata. Chat accepts /create, /ticket, /escalate, /account, /diagnostics, and /similar. Approving an escalation remains a separate human action in My tickets.

### CPU Transformer comparison

Install the optional requirements-training.txt into the project venv. Run scripts/acquire_bert.ps1, then python -m ml.train_transformer after acquiring the ticket data. This fine-tunes [Google BERT-Tiny](https://huggingface.co/google/bert_uncased_L-2_H-128_A-2) locally for four epochs. The [measured Transformer report](artifacts/bert.json) scored 0.406 macro-F1 vs 0.475 for logistic regression on the same 657 held-out tickets. Two training runs reproduced the confusion matrix. The compact baseline remains the suggestion model; neither classifier should independently route sensitive incidents.

## What the local verification established

| Question | Result | Evidence |
|---|---|---|
| Do ticket permissions and lifecycle transitions hold? | 168/168 scripted API cases matched expectations, including denied writes. | [Lifecycle matrix](artifacts/contracts.json) |
| Does the workflow select the right action and terminate? | 36/36 offline diagnostic, follow-up and source-lookup probes passed. Each of the 12 registered tools also has an API contract check. | [Workflow report](artifacts/workflow.json) · [API tests](tests/test_entrypoints.py) |
| Can retrieval find the right runbook? | Recall@5 on 24 relevant synthetic questions: lexical 1.000, dense 1.000, hybrid 1.000, reranked 0.417. Four off-topic questions were scored separately. | [Retrieval report](artifacts/retrieval.json) |
| Does the local LLM answer the question? | 13/13 cited answers were exact source text. Only 11/16 probes met both the reference-fact and citation checks; 3/4 off-topic questions received no citation. | [Ollama answer report](artifacts/answer_quality.json) |
| Is the proposed escalation team correct? | 9/12 correct on a balanced synthetic two-team fixture; all 12 required approval. Network symptoms without recognized terms went to the service desk. | [Routing report](artifacts/routing.json) |
| Can the stack be run locally? | 25 tests passed on Windows and in the Linux image. Core backend statement coverage: 813/900 (90.3%). PostgreSQL, API, browser UI and 40/40 loopback evidence lookups verified. | [Test commands](TESTING.md) · [Load report](artifacts/load.json) |

![Classifier metrics and confusion matrix from the local application](docs/images/model-performance.png)

**Limitations and next improvements.** The routing target (90%) and classifier target (0.85 macro-F1) were missed. Before changing either, obtain a separate, licensed development split with more minority-class examples and representative network symptoms. The local model sometimes quotes the right runbook but omits the requested instruction; evaluate evidence selection and abstention separately on new prompts. Anonymous bearer sessions, per-worker limits and the small load probe are not enterprise SSO, distributed throttling or a production capacity estimate.

Original code and runbooks: [MIT license](LICENSE). Training data: CC BY 4.0 with attribution and exclusions in [data provenance](data/SOURCES.md). Third-party models retain their own licenses. 
