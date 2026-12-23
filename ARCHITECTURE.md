# Architecture

SupportIQ is a local-first portfolio application. Its key distinction is between reading evidence, suggesting an action and committing an authorized change.

~~~mermaid
flowchart LR
    UI[Streamlit] --> S[Support service]
    API[FastAPI] --> S
    S --> W[LangGraph read-only router]
    W --> K[Versioned runbooks]
    W --> D[Simulated service fixtures]
    K --> P[Offline / Ollama / Groq evidence selector]
    S --> T[Validated requester tools]
    T --> DB[(SQLAlchemy / PostgreSQL or SQLite)]
    H[Explicit human decision] --> DB
    DB --> A[Ticket events and audit metadata]
~~~

## Boundaries and trade-offs

- **Two entry points, one policy.** Browser UI and HTTP endpoints call shared Python services. Ownership checks and approval transitions belong in the store, not in the prompt. API-only transport limits are not a substitute for service authorization.
- **Bounded orchestration.** Read-only requests traverse the graph once. Explicit chat commands invoke registered tools; arbitrary model outputs cannot issue database writes. The human decision endpoint is not in the tool registry.
- **Two storage lifecycles.** PostgreSQL or SQLite stores tickets, roles and turns. SQLite FTS5 plus a versioned vector cache stores derived local knowledge. Superseded versions are not retrieved for current advice but remain available to resolve old citations. Exact vector search is deliberately used instead of running another database for 12 runbooks.
- **Model interface.** The optional inference provider returns a bounded list of source sentence indexes, not free-form instructions. Invalid output falls back visibly to source text. An exact quote is evidence of provenance, not proof of relevance.
- **Transactions.** An owner/request key makes writes replayable. Approved escalation, assignment and ticket history commit together. A chat turn releases the database connection during inference and checks whether its context changed before storing the answer.
- **Deployment.** Local Compose runs web UI, API and PostgreSQL. A hosted Streamlit worker uses the service directly, without assuming it can run a separate persistent API or Ollama. [Deployment guide](docs/DEPLOYMENT.md).
