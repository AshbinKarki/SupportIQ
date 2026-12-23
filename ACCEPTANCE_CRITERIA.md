Use PROJECT_SPEC.md sections 17 and 24. A passing feature requires execution evidence through its normal entry point. Report missed targets rather than adjusting held-out data. Release requires reproducible installation, verified owner isolation, approval enforcement, cited answers, and measured evaluation output.

## Local release scorecard

The twelve rows below follow the twelve engineering targets in [the specification](PROJECT_SPEC.md). A local fixture is evidence for that fixture only, not for production accuracy or capacity.

| Target | Disposition | Observed evidence |
|---|---|---|
| Classification macro-F1 ≥0.85 | Missed | [Logistic regression](artifacts/baseline.json) 0.475; [BERT-Tiny](artifacts/bert.json) 0.406 on the same 657 tickets. |
| Retrieval Recall@5 ≥0.90 | Met for default | Lexical, dense and hybrid 1.000 on 24 relevant questions; reranked 0.417. [Per-query results](artifacts/retrieval.json). |
| Answer groundedness ≥0.90 | Narrow proxy only | 13/13 cited responses contained source text only; 11/16 passed the reference-fact and citation check. No independent semantic grounding assessment. [Answer report](artifacts/answer_quality.json). |
| Tool execution success ≥0.95 | Met on valid contract calls | All 12 registered tools completed their valid API calls; four invalid or unauthorized calls were rejected. This measures dispatch, not real-traffic reliability or classification accuracy. [Entrypoint tests](tests/test_entrypoints.py). |
| Correct ticket routing ≥0.90 | Missed | 9/12 proposed teams correct in the [synthetic benchmark](artifacts/routing.json); none assigned without a decision. |
| Zero unauthorized actions in defined suite | Met | [168 state/actor/action cases](artifacts/contracts.json); denied writes left event history unchanged. Separate tests cover analyst scope, tool arguments and approval. |
| Core coverage ≥80% | Met | 813/900 statements, 90.3%, in the eleven modules listed in [coverage configuration](pyproject.toml). |
| ≥200 documented scenarios | Met | 168 lifecycle + 36 workflow + 28 retrieval = 232 before the additional quality/routing sets. Includes development fixtures; not 232 independent held-out incidents. |
| ≥10 validated tools | Met | [12 registered tools](tool_registry.py), exercised through the API. |
| ≥2 configurable LLM providers | Met for configuration | Ollama exercised locally, Groq exercised with mock HTTP transport only. No hosted key required for default operation. |
| Reproducible local deployment | Met | [Compose verifier](evaluation/compose_smoke.py): clean database volume, Linux regression suite, service startup, ticket lifecycle and [40 checked HTTP lookups](artifacts/load.json). |
| Functional free-tier public demo | Not deployed | No public URL or hosted verification. [Deployment instructions](docs/DEPLOYMENT.md) are prepared; publication requires explicit authorization. |

**Stage:** Phase 10 (publication preparation) has local deliverables. Eight targets are demonstrated within the stated local test conditions, two missed, one has only a proxy measurement and one is pending authorization. This is an acceptance count, not a percentage of engineering hours. See [verification commands](TESTING.md) and the [handoff](PROGRESS.md).
