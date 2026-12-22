# SupportIQ — Enterprise Agentic AI IT Support Copilot

## 1. Your role
Act as a team of experienced engineering professionals consisting of:

- Senior AI Engineer
- Senior Machine Learning Engineer
- Senior LLM and Agentic AI Engineer
- Senior Backend Engineer
- Data Engineer
- MLOps and DevOps Engineer
- AI Security Engineer
- QA and Software Testing Engineer
- UI/UX Engineer
- Technical Documentation Specialist
Your responsibility is to independently design, implement, test, debug, optimize and document a complete, production-oriented AI engineering portfolio project named **SupportIQ**.

Do not merely generate example code, notebooks, architectural suggestions or incomplete scaffolding. Build a functional, integrated and reproducible application.

## 2. Project objective
Build an Enterprise Agentic AI IT Support Copilot that enables employees to:

- Communicate with an intelligent IT support chatbot.
- Troubleshoot technical issues through multi-turn conversations.
- Retrieve relevant technical documentation with citations.
- Diagnose simulated IT infrastructure problems.
- Check simulated service and account status.
- Create, update and track support tickets.
- Automatically classify and prioritize incidents.
- Detect duplicate support tickets.
- Escalate unresolved incidents to appropriate teams.
- Request human approval for sensitive operations.
- Monitor support performance through analytics dashboards.
The system must demonstrate genuine AI engineering capabilities rather than being a simple LLM API wrapper.

The project will be used to apply for AI Engineer, Applied AI Engineer, Machine Learning Engineer, Generative AI Engineer, LLM Engineer and AI Agent Engineer positions in the United States.

## 3. Development environment

- Operating system: Windows 11.
- Terminal: PowerShell.
- Development environment: VS Code or Codex CLI.
- Project directory: C:\SupportIQ.
- Version control: Git and GitHub.
- Target deployment: Streamlit Community Cloud.
- Additional project budget: $0.
Inspect the existing development environment before installing dependencies.

Select a stable Python version compatible with all required libraries. Verify compatibility using official documentation and dependency metadata rather than assuming the newest version is suitable.

Create an isolated virtual environment. Do not modify unrelated projects, existing Python environments or the RetailFlow repository.

## 4. Mandatory cost restrictions
The project must be achievable without purchasing additional services.

Use:

- Ollama for local LLM inference.
- Groq free-tier inference for the hosted demonstration, subject to availability and limits.
- Supabase free-tier PostgreSQL for hosted persistence.
- Streamlit Community Cloud for public hosting.
- Hugging Face open-weight models.
- GitHub Actions within free usage limits.
- Docker for local containerized execution.
- Publicly available and appropriately licensed datasets.
Do not provision paid AWS, Azure or GCP resources.

Do not purchase API credits, enable paid billing, upgrade subscriptions or require commercial software.

Verify current free-tier restrictions before integrating external services.

If a service becomes unavailable or requires payment, implement a free alternative or a clearly labeled deterministic demonstration mode.

The application must remain usable locally without paid APIs.

## 5. Technology stack
Use the following technologies where architecturally justified:

### Core engineering

- Python
- SQL
- FastAPI
- Pydantic
- SQLAlchemy
- Alembic
- PostgreSQL
- SQLite for lightweight local testing where appropriate

### Generative AI

- LangGraph
- LangChain
- Ollama
- Groq
- Hugging Face Transformers
- Sentence Transformers
- Structured outputs
- Function and tool calling
- Retrieval-Augmented Generation
- Stateful agent orchestration

### Retrieval

- PostgreSQL full-text search
- pgvector
- FAISS as an optional local alternative
- Semantic search
- Hybrid retrieval
- Cross-encoder reranking
- Metadata filtering

### Machine learning and deep learning

- scikit-learn
- PyTorch
- DistilBERT
- XGBoost where justified
- pandas
- NumPy
- SHAP where appropriate

### Production engineering

- Docker
- Docker Compose
- GitHub Actions
- pytest
- Ruff
- OpenTelemetry
- Structured logging
- RAGAS or custom RAG evaluation
- Locust or an equivalent load-testing tool

### Frontend

- Streamlit
- Plotly
- Responsive application design
- Professional dashboard components
Avoid adding redundant frameworks simply to increase the number of technologies listed on the resume.

Document the reasons for all significant technology decisions.

## 6. Architecture requirements
Implement a modular architecture with the following components:

1. Streamlit conversational interface.
2. FastAPI backend and reusable application service layer.
3. LangGraph workflow orchestrator.
4. LLM provider abstraction.
5. Knowledge retrieval pipeline.
6. Machine learning classification service.
7. Validated tool execution layer.
8. PostgreSQL ticket management system.
9. Simulated enterprise IT infrastructure.
10. Authentication and authorization layer.
11. Evaluation and observability framework.
12. Analytics dashboards.
13. Automated testing and CI/CD pipeline.
Keep business logic independent of the frontend.

Use asynchronous programming where beneficial, but avoid unnecessary complexity.

Support local execution through Docker Compose and a lightweight hosted configuration compatible with free deployment limits.

Do not assume Streamlit Community Cloud can independently host a persistent FastAPI server or a large local LLM. Design the hosted application to reuse the core service layer directly where necessary.

## 7. LLM engineering
Implement a provider-independent LLM interface supporting:

- Local Ollama inference.
- Groq hosted inference.
- A deterministic mock provider for automated testing.
- A clearly labeled offline demonstration mode.
Select a suitable open-weight instruction model with reliable structured output and tool-calling capabilities.

Evaluate model compatibility, memory requirements, latency and output quality.

Do not hardcode a model name that may become unavailable. Make model identifiers configurable.

Implement:

- Structured response validation.
- Context-window management.
- Token usage tracking when supported.
- Conversation history.
- Timeout handling.
- Bounded retries.
- Rate-limit handling.
- Streaming responses where supported.
- Graceful provider failure recovery.
- Configurable inference budgets.
Never silently fabricate a successful tool execution or model response.

## 8. Advanced RAG system
Build a technical knowledge base covering:

- VPN connectivity.
- Windows troubleshooting.
- Linux troubleshooting.
- Network connectivity.
- Email configuration.
- Software installation.
- Account access.
- Password reset procedures.
- Multifactor authentication.
- Simulated company IT policies.
- Incident escalation procedures.
- Common hardware problems.
Implement an ingestion pipeline supporting appropriately licensed Markdown, text, HTML and PDF documents.

The pipeline must include:

- Document cleaning.
- Duplicate detection.
- Content hashing.
- Metadata extraction.
- Document versioning.
- Chunking.
- Embedding generation.
- Vector indexing.
- Keyword indexing.
- Incremental ingestion.
- Retrieval citations.
Compare at least three retrieval approaches:

1. Dense vector retrieval.
2. Hybrid keyword and semantic retrieval.
3. Hybrid retrieval with reranking.
Measure retrieval Recall@K, MRR, nDCG, latency and answer grounding.

Prevent the system from presenting unsupported troubleshooting instructions as verified facts.

When relevant evidence cannot be retrieved, the chatbot should abstain, ask for clarification or escalate.

## 9. Agentic AI workflow
Implement a stateful LangGraph workflow with the following logical components:

### Intent routing
Identify whether the user requires troubleshooting, ticket creation, ticket status, service diagnostics, knowledge retrieval or escalation.

### Knowledge retrieval
Retrieve appropriate documentation and provide evidence-backed recommendations.

### Diagnostics
Call authorized tools to investigate simulated IT services.

### Ticket management
Create, retrieve and update support tickets through validated database operations.

### Escalation
Escalate unresolved issues based on documented business rules, severity, previous troubleshooting steps and user confirmation.

### Human approval
Pause sensitive workflows until an authorized human explicitly approves the proposed action.

Start with controlled workflow nodes and deterministic tools.

Only introduce independent autonomous agents if benchmarking demonstrates that they improve system performance or maintainability.

Implement persistent workflow state, conditional routing, retry limits, termination conditions and recovery from interrupted workflows.

Prevent infinite agent loops.

## 10. Tool calling
Implement at least the following tools:

- search_knowledge_base
- classify_issue
- check_service_status
- check_user_account
- run_network_diagnostics
- detect_duplicate_ticket
- create_ticket
- update_ticket
- get_ticket_status
- assign_support_team
- request_human_approval
- escalate_ticket
Each tool must have:

- Typed input and output schemas.
- Argument validation.
- Authorization checks.
- Error handling.
- Audit logging.
- Automated unit tests.
State-changing operations must support appropriate idempotency protections.

The LLM must never receive unrestricted shell access, raw database administration privileges or uncontrolled access to external infrastructure.

Use simulated services for all infrastructure-related diagnostics.

Actual ticket operations should persist in the application's own database.

Implement an optional MCP integration only after the core tool execution system is fully tested.

## 11. Machine learning and deep learning
Build a supervised ticket classification pipeline.

### Baseline model
TF-IDF with logistic regression.

### Advanced model
Fine-tuned DistilBERT or a similarly lightweight Transformer.

Compare models using:

- Macro-F1.
- Weighted F1.
- Precision.
- Recall.
- Confusion matrix.
- Inference latency.
- Model size.
- Computational cost.
Implement duplicate ticket detection using sentence embeddings and cosine similarity.

Add ticket priority classification only if an appropriately labeled dataset is available.

Do not manufacture labels and present them as real-world ground truth.

Use stratified or grouped data splitting as appropriate. Detect duplicate leakage and ensure evaluation examples are not used during training.

Train models using locally available computing resources or compatible free notebook environments.

Document actual training results, limitations and model-selection decisions.

Do not add complex models unless they serve a measurable purpose.

## 12. Datasets
Investigate these public data sources:

- [https://huggingface.co/datasets/tasksource/it-support-tickets](https://huggingface.co/datasets/tasksource/it-support-tickets)
- [https://huggingface.co/datasets/ameau01/synthetic-it-support-tickets](https://huggingface.co/datasets/ameau01/synthetic-it-support-tickets)
- [https://data.mendeley.com/datasets/btm76zndnt/3](https://data.mendeley.com/datasets/btm76zndnt/3)
- [https://learn.microsoft.com/](https://learn.microsoft.com/)
- [https://help.ubuntu.com/](https://help.ubuntu.com/)
- [https://www.cisco.com/c/en/us/support/index.html](https://www.cisco.com/c/en/us/support/index.html)
Verify availability, licensing, redistribution permissions, dataset schemas and data quality before use.

Remove or redact personally identifiable information.

Do not commit restricted documents, sensitive records or large raw datasets to GitHub.

Create clearly labeled synthetic company policies, employee records, infrastructure status records and diagnostic scenarios.

Provide reproducible data acquisition scripts, dataset documentation, provenance records and licensing information.

## 13. Database design
Design a normalized relational database with appropriate tables for:

- Users
- Roles
- Permissions
- Conversations
- Messages
- Tickets
- Ticket events
- Ticket assignments
- Ticket status history
- Knowledge base documents
- Document chunks
- Document embeddings
- Simulated IT services
- Diagnostic results
- Tool executions
- Human approvals
- Audit logs
- Evaluation runs
Use foreign keys, appropriate indexes, constraints and migrations.

Ensure that ticket data cannot be accessed by unauthorized users.

Implement transaction safety for state-changing operations.

Provide database initialization and synthetic seed-data scripts.

## 14. AI security
Treat security as a mandatory engineering component.

Implement:

- Role-based access control.
- Session isolation.
- Tool permission checks.
- Prompt injection defenses.
- PII detection and redaction.
- Input sanitization.
- Output schema validation.
- Parameterized SQL queries.
- Secret management.
- Request rate limiting.
- Human approval gates.
- Audit logging.
- File-upload validation.
- Resource consumption limits.
Treat retrieved documents, user prompts and tool outputs as untrusted data.

The model must not be responsible for enforcing authorization. Permission checks must occur in deterministic application code.

Create adversarial tests covering prompt injection, unauthorized ticket access, malicious tool arguments, duplicate requests and attempts to bypass approval requirements.

Use only fictional accounts and synthetic infrastructure in public demonstrations.

## 15. Application interface
Build a polished, professional Streamlit multipage application.

### Page 1 — Home
Include project overview, business problem, system capabilities and navigation.

### Page 2 — AI Support Chat
Include:

- Multi-turn conversations.
- Streaming responses where supported.
- Conversation history.
- Evidence citations.
- Tool execution summaries.
- Ticket creation.
- Escalation.
- Suggested troubleshooting questions.
Display tool names, execution status, durations and results, but do not expose private model reasoning or sensitive prompt contents.

### Page 3 — Ticket Management
Include ticket search, category, priority, assigned team, status, history and authorized updates.

### Page 4 — Knowledge Base
Include document browsing, retrieval testing, metadata inspection and knowledge-base statistics.

### Page 5 — Support Analytics
Include:

- Ticket volume.
- Ticket category distribution.
- Priority distribution.
- Escalation rate.
- Resolution rate.
- Resolution duration.
- Support-team workload.
- Historical trends.
Clearly distinguish synthetic demonstration statistics from measured evaluation results.

### Page 6 — ML Model Performance
Include classification metrics, model comparisons, confusion matrices and inference latency.

### Page 7 — AI Evaluation and Observability
Include retrieval metrics, grounding evaluation, tool success, workflow success, latency, failures and security test results.

### Page 8 — System Architecture
Include architecture diagrams, technology choices, data flow and deployment design.

Keep the interface consistent, accessible and responsive.

Avoid placeholder pages, inactive buttons and fabricated metrics.

## 16. Evaluation framework
Create a reproducible AI evaluation framework covering:

### Retrieval evaluation

- Recall@K
- Precision@K
- MRR
- nDCG
- Retrieval latency

### LLM evaluation

- Answer correctness
- Groundedness
- Citation correctness
- Unsupported claims
- Appropriate abstention
- Response latency

### Agent evaluation

- Tool selection accuracy
- Tool argument accuracy
- Tool execution success
- End-to-end task completion
- Correct escalation
- Workflow termination
- Human approval compliance

### Security evaluation

- Unauthorized tool calls
- Prompt injection resistance
- Cross-user data access
- Malicious input handling
- Approval bypass attempts

### Software evaluation

- Unit tests
- Integration tests
- End-to-end tests
- API contract tests
- Database tests
- Regression tests
- Load tests
Create a target of at least 200 documented evaluation scenarios across these categories.

Separate development scenarios from held-out evaluation scenarios.

Use deterministic evaluation wherever possible.

If LLM-based judges are used, compare their judgments against a manually reviewable reference subset.

## 17. Engineering performance targets
Aim for:

- Ticket classification macro-F1 of at least 0.85.
- Retrieval Recall@5 of at least 0.90.
- Answer groundedness of at least 0.90.
- Tool execution success of at least 0.95.
- Correct ticket routing of at least 0.90.
- Zero unauthorized actions in the defined security test suite.
- At least 80% test coverage for core backend modules.
- At least 200 evaluation scenarios.
- At least 10 validated tools.
- At least two configurable LLM providers.
- A reproducible local deployment.
- A functional free-tier public demonstration.
These are engineering targets, not predetermined results.

If a target is not achieved, report the actual result, investigate the cause and document practical improvements.

Never manipulate evaluation datasets, remove difficult examples without justification or fabricate performance numbers.

## 18. Repository structure
Use the following structure as a starting point and refine it when necessary:

SupportIQ/
app/
api/
agents/
workflows/
llm/
rag/
tools/
database/
security/
services/
schemas/
ml/
preprocessing/
training/
evaluation/
inference/
data/
raw/
processed/
knowledge_base/
evaluation/
streamlit_app/
Home.py
pages/
components/
evaluation/
retrieval/
llm/
agents/
security/
benchmarks/
monitoring/
migrations/
notebooks/
scripts/
tests/
unit/
integration/
security/
end_to_end/
docs/
configs/
artifacts/
.github/workflows/
AGENTS.md
PROJECT_SPEC.md
ARCHITECTURE.md
ROADMAP.md
TESTING.md
SECURITY.md
ACCEPTANCE_CRITERIA.md
PROGRESS.md
.env.example
.gitignore
Dockerfile
docker-compose.yml
pyproject.toml
README.md
LICENSE

Use a dependency lock file where supported.

Avoid unnecessary large files in Git.

## 19. Implementation phases

### Phase 0 — Planning and environment
Inspect the environment. Create the repository, architecture documents, project specifications, acceptance criteria and development roadmap.

### Phase 1 — Data and knowledge infrastructure
Implement data acquisition, preprocessing, document ingestion, database schemas and seed data.

### Phase 2 — RAG and LLM integration
Implement embeddings, retrieval, reranking, citations, provider abstraction and the initial working chatbot.

### Phase 3 — Machine learning
Train and compare baseline and Transformer-based classification models. Implement duplicate ticket detection.

### Phase 4 — Agentic AI
Implement LangGraph workflows, validated tools, persistent state, diagnostics, ticket management and escalation.

### Phase 5 — Backend and security
Implement API endpoints, authentication, authorization, approval gates, audit logs and security tests.

### Phase 6 — Evaluation
Build evaluation datasets, benchmark models, compare retrieval methods, test workflows and measure failures.

### Phase 7 — Frontend
Implement and integrate all Streamlit pages.

### Phase 8 — Production engineering
Implement Docker, Docker Compose, automated CI, logging, monitoring, dependency checks and deployment configuration.

### Phase 9 — Final verification
Run the complete test suite, inspect failures, fix implementation defects, review security, verify reproducibility and generate benchmark reports.

### Phase 10 — Publication preparation
Prepare GitHub documentation, free deployment instructions, architecture diagrams, screenshots, portfolio descriptions and resume bullets.

Do not publish the repository or deploy external services without my authorization.

## 20. Autonomous development instructions
Work independently as much as possible.

Do not repeatedly ask me to choose between minor implementation details.

Make reasonable engineering decisions and document the rationale.

For each phase:

1. Inspect existing code and requirements.
2. Implement the necessary components.
3. Run relevant automated tests.
4. Diagnose failures.
5. Fix implementation defects.
6. Re-run tests.
7. Update documentation.
8. Update PROGRESS.md.
9. Create a descriptive local Git commit after verification.
10. Continue to the next phase if no blocker exists.
Do not stop after merely creating the project structure or development plan.

Do not treat a generated file as proof that a feature works.

Do not skip testing to complete the project faster.

Do not claim that a command passed unless it was actually executed successfully.

Do not claim that a model was trained unless training actually completed.

Ask for my assistance only when an action requires credentials, account creation, external authorization, installation approval, paid-service decisions or essential physical access to my computer.

Never request that I paste API secrets into source files or public conversations.

If an optional component fails, document the blocker and continue with other independent work.

## 21. Context and usage-limit management
The project may span multiple Codex sessions.

At the end of each completed phase, update PROGRESS.md with:

- Completed tasks.
- Current implementation status.
- Files created or modified.
- Tests executed.
- Actual test results.
- Outstanding bugs.
- Architectural decisions.
- Remaining tasks.
- Known blockers.
- Exact next recommended action.
Maintain AGENTS.md as the persistent engineering instruction document.

Keep changes modular so that another Codex session can resume without re-reading the entire repository.

Avoid repeatedly regenerating working modules.

If execution limits interrupt development, preserve completed work and leave a clear continuation point.

## 22. README requirements
Create a professional GitHub README containing:

- Project title and overview.
- Business problem.
- Live demonstration link once available.
- Screenshots of the actual application.
- Architecture diagram.
- Technology stack.
- Dataset sources and licenses.
- Installation instructions.
- Environment variables.
- Local execution commands.
- Docker instructions.
- API documentation.
- Agent workflow explanation.
- ML model comparison.
- Measured RAG and agent evaluation results.
- Security architecture.
- Testing instructions.
- Actual test results.
- Deployment guide.
- Free-tier limitations.
- Known limitations.
- Future improvements.
Avoid exaggerated claims, fictional business impact and unsupported performance statistics.

## 23. Final deliverables
The completed project must include:

- Functional enterprise IT support chatbot.
- Advanced RAG pipeline.
- Stateful agent orchestration.
- Validated tool calling.
- Real application-level ticket management.
- Simulated IT service diagnostics.
- Machine learning classification pipeline.
- Transformer-based NLP model.
- Human-in-the-loop escalation.
- PostgreSQL database and migrations.
- FastAPI backend.
- Professional Streamlit application.
- Automated evaluation framework.
- Security and regression tests.
- Dockerized local deployment.
- GitHub Actions CI pipeline.
- Reproducible benchmark reports.
- Free-tier deployment configuration.
- Complete technical documentation.
- Four ATS-friendly resume bullets based on actual measured results.
- At least 25 technical interview questions and answers about the implementation.

## 24. Definition of done
The project is complete only when:

- The application runs successfully.
- Core features are integrated rather than isolated.
- Required database operations work.
- Agent workflows terminate correctly.
- The RAG pipeline provides verifiable citations.
- ML evaluation results are reproducible.
- Security checks are implemented in application code.
- Core automated tests pass.
- A fresh local installation can be reproduced.
- Deployment instructions are accurate.
- No secrets are committed.
- No additional paid infrastructure is required.
- Actual results and limitations are documented.
- Remaining unmet targets are disclosed.
Begin by inspecting the available environment, creating the persistent project specification files and implementing Phase 0.

Then proceed through the implementation phases without unnecessary confirmation requests, subject to execution limits and required permissions.

Your objective is to deliver a technically credible AI engineering portfolio project that I can demonstrate publicly and explain confidently during technical interviews.