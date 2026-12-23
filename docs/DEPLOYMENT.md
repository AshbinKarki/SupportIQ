# Free demonstration deployment

**Public demo:** [supportab.streamlit.app](https://supportab.streamlit.app/) serves [AshbinKarki/SupportIQ](https://github.com/AshbinKarki/SupportIQ) on Streamlit Community Cloud from the main branch, using Python 3.13. No hosted model, external database or billing was enabled.

## Streamlit Community Cloud

Once authorized, connect the intended GitHub repository, choose the branch and **Home.py**, and select Python 3.13 in Advanced settings. The root requirements.txt points to the application lockfile. Do not use the training requirements, run Ollama in the cloud worker, or start a FastAPI sidecar. [Official deployment steps](https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app/deploy).

Keep SUPPORTIQ_PROVIDER=offline and SUPPORTIQ_RETRIEVAL=lexical for the lowest-resource demo. This mode needs no inference account. The packaged runbooks and benchmark reports are local; SQLite on a cloud worker must not be treated as durable ticket storage.

## Optional persistent tickets

Use only an existing or authorized **Supabase Free** project. Copy the Postgres connection details from its Connect dialog. Use the session pooler if the runtime requires IPv4. Configure DATABASE_URL as a root-level Streamlit secret, using the postgresql+psycopg URL scheme, percent-encoded user/password components, and TLS (sslmode=require or stronger). Use a dedicated database/role with permission to maintain the SupportIQ schema. Do not paste credentials into Git or chat. Startup runs Alembic; use a separate synthetic database, never an unrelated application schema.

[Connection guidance](https://supabase.com/docs/guides/database/connecting-to-postgres) · [Free-plan terms](https://supabase.com/pricing). Free projects can pause after inactivity and are quota-limited; check current terms before provisioning. If free capacity is unavailable, use the local demo rather than changing billing.

## Optional hosted inference

Only on a confirmed free Groq account, set SUPPORTIQ_PROVIDER=groq, a currently available SUPPORTIQ_CHAT_MODEL, and GROQ_API_KEY in the host secret manager. Model eligibility and request/token quotas vary; consult the [rate limits](https://console.groq.com/docs/rate-limits). The adapter was contract-tested without a hosted key. There is no automatic paid failover.

## Acceptance after an authorized deployment

Open a fresh browser session. Check a cited MFA response, create a fictional ticket, review and approve escalation, then resolve it. A separate session must not see it. Verify persisted database state across an app restart with the same API principal in a compatible API deployment; the hosted Streamlit app alone does not expose the FastAPI routes. Do not treat a public health-check URL as proof of these behaviors.
