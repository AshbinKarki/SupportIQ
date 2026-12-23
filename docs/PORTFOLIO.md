# SupportIQ portfolio notes

## Four resume bullets

- Built an offline-capable IT support copilot with FastAPI, Streamlit, LangGraph and PostgreSQL; integrated 12 validated tools, durable chat, ticket replay protection and requester-approved escalation across eight interface views.
- Evaluated BM25, dense embeddings, reciprocal-rank fusion and cross-encoder reranking across 28 synthetic queries. Hybrid retrieval achieved 1.00 Recall@5 and 0.979 MRR on 24 relevant queries; reported off-topic abstention separately.
- Fine-tuned a two-layer BERT on CPU and compared it against TF-IDF/logistic regression on 657 unchanged held-out tickets. Excluded 245 potentially overlapping training rows; measured macro-F1 of 0.406 versus 0.475 and retained the smaller model for suggestions.
- Built a reproducible evaluation harness covering 168 ticket lifecycle and access contracts and 36 deterministic workflow probes; verified session isolation, replay handling and approval gates using synthetic fixtures.

## Technical interview questions and answers

1. **What can a user actually do?** Ask for cited troubleshooting guidance, inspect fictional service status, create and resolve database-backed tickets, and approve or decline escalation. Diagnostics do not touch real infrastructure.
2. **Why have both a service layer and FastAPI?** Streamlit can call the service directly on Community Cloud; other clients can use the API. Both paths use the same ticket ownership and transaction checks.
3. **Where does the agent have discretion?** The graph chooses retrieval or a simulated diagnostic. An optional LLM selects evidence sentence indexes; no model output directly executes arbitrary writes.
4. **How do you prevent infinite loops?** The read-only graph routes to one terminal action. Supported state-changing chat commands follow a separate validated dispatcher.
5. **What survives a restart?** Tickets, events, approvals, tool metadata and conversation turns live in the service database. API clients must retain their bearer token. An anonymous browser refresh can create a new identity.
6. **How does the service prevent duplicate tickets on network retries?** A unique owner/request-ID constraint and stored payload comparison return the original record on matching replay and reject conflicting reuse.
7. **How is duplicate *content* different?** Similarity proposes existing tickets; it does not suppress legitimate new ones. A request key identifies the same write, not just a similar description.
8. **Why require human approval outside the tool registry?** A model must not both propose and authorize a sensitive action. Only an authenticated requester can decide their own pending request.
9. **What happens if I resolve before approval?** Resolution cancels pending escalation, so an outdated approval cannot later route the resolved ticket.
10. **How are sessions isolated?** The server hashes the bearer secret, resolves the account and uses its ID in database queries. The request body cannot select another account.
11. **What can an operations analyst read?** A trusted local administrator can grant permission to view aggregate ticket counts. The role does not grant access to another requester's ticket text.
12. **How do migrations handle old installations?** A frozen first revision adopts matching legacy tables and creates missing ones. Later revisions add features; startup upgrades under a transaction rather than resetting data.
13. **How does incremental ingestion work?** The importer hashes cleaned content and adds a version only when that file changes. A withdrawn runbook is removed from the current index but its historical source is retained.
14. **Why not deploy a separate vector database?** Exact cosine search over the small local corpus is reproducible and requires no paid infrastructure. It is not evidence that this design will scale to millions of chunks.
15. **What is reciprocal-rank fusion?** Each candidate accumulates inverse-rank contributions from keyword and dense result lists. Combining ranks avoids assuming that BM25 and cosine have comparable score scales.
16. **Did reranking improve results?** It rejected all four unrelated probes, but the tested positive-logit threshold also removed relevant passages: Recall@5 fell to 0.417. It is an optional experiment, not the default.
17. **Is an exact citation proof that the answer is correct?** No. It proves provenance; an irrelevant quote can still be faithfully cited. Relevance, abstention and grounding need separate evaluation.
18. **What happens during a provider outage?** A bounded retry is allowed for selected transient failures. If the response fails validation or the provider is unavailable, the app labels the fallback and displays source text rather than claiming inference succeeded.
19. **Why no streamed partial JSON?** The presenter needs a complete validated list of sentence indexes. Emitting fragments as advice would bypass validation.
20. **How did you guard against training leakage?** Compare normalized training tickets with the original test split using character n-gram cosine. Exclude suspicious training overlaps and keep all test tickets; record exactly what was removed.
21. **Why did both classifiers struggle?** One verified cause is that overlap filtering removed all 45 EOL training examples while 58 EOL examples remained in test. Language mismatch and class imbalance are additional hypotheses. A cleaner independently grouped dataset is preferable to relaxing the filter to inflate scores.
22. **Why retain logistic regression?** It scored higher on macro-F1, required less storage and had lower measured batch inference latency. Its category is advisory, not an authorization or routing decision.
23. **Where does priority come from?** A deterministic rule maps reported impact to priority. It is not a learned label and should not be described as calibrated incident severity.
24. **What do 232 scenarios mean?** There are 168 generated state/actor/action contracts, 36 workflow checks and 28 retrieval queries. Many are related; they are not 232 independent real-world incidents.
25. **What would you change before serving real employees?** Replace anonymous sessions with enterprise SSO and revocation, define retention and DLP, use distributed quotas and monitoring, and evaluate against representative labeled incidents and actual operational load.
