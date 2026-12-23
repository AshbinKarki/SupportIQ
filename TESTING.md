# Verification

Run from the repository root with the project Python 3.13 virtual environment. The default suite requires neither model downloads nor external accounts.

~~~powershell
.\.venv\Scripts\python -m unittest discover -s tests -v
.\.venv\Scripts\python -m evaluation.contracts
.\.venv\Scripts\python -m evaluation.workflows
~~~

For statement coverage, install the optional verification dependencies and run:

~~~powershell
.\.venv\Scripts\python -m pip install -r requirements-verification.txt
.\.venv\Scripts\python -m coverage run -m unittest discover -s tests -v
.\.venv\Scripts\python -m coverage report --fail-under=80
.\.venv\Scripts\ruff check .
~~~

The eleven measured modules are explicitly listed in pyproject.toml. Training scripts, views and migrations are outside the statement-coverage denominator; AppTest and migration tests exercise their relevant application contracts separately. The API contract matrix bypasses only transport throttling to construct independent fixtures. Rate limits have separate tests.

## Other reproducible runs

- **Local HTTP load and end-to-end stack:** python -m evaluation.compose_smoke. Requires Docker. Builds the image, starts PostgreSQL/API/UI under a unique project name on ephemeral loopback ports, exercises ticket approval and resolution, then runs 40 checked lookups at concurrency four. Its cleanup removes only that probe's resources. Use --screenshots chrome with an installed Chrome to capture the actual application.
- **Local model answer quality:** python -m evaluation.answer_quality --model MODEL. Requires a locally installed Ollama instruction model. Reports exact-source support, expected key facts, citation match, abstention, provider failures/fallbacks and latency separately. The small English reference set is not a production estimate.
- **Retrieval variants:** python -m evaluation.retrieval with the local embedding model and pinned reranker described in the README.
- **Proposed ticket routing:** python -m evaluation.routing creates 12 labeled fictional intakes through the API, requests escalation and compares the proposed team before approval. Wrong proposals are reported, not removed.
- **Classification:** the README lists the pinned data acquisition and CPU training commands. Predictions are not used as authorization inputs.

Reports live in [artifacts](artifacts/). Read [progress](PROGRESS.md) for what was actually executed, with limitations.
