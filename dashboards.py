"""Read-only dashboard views; operational and evaluation data stay separate."""
import json
from pathlib import Path

import pandas as pd
import streamlit as st

from knowledge import preview_upload

ARTIFACTS = Path(__file__).resolve().parent / "artifacts"


def overview():
    st.title("SupportIQ")
    st.write("Troubleshoot an IT issue, check a simulated service, or track a ticket through resolution.")
    st.markdown("**Support chat** cites runbooks and checks service status. Try “Is VPN down?” "
                "followed by “What is its status now?”")
    st.markdown("**My tickets** records the impact and history of an issue. Escalation requires your approval.")
    st.caption("This local portfolio demo uses fictional infrastructure. Ticket changes are real database writes.")


def knowledge_base(desk):
    st.title("Knowledge base")
    catalog = desk.catalog()
    st.metric("Current runbooks", len(catalog))
    if catalog:
        selection = st.selectbox("Browse a runbook", catalog, format_func=lambda d: d["title"])
        st.text(selection["body"])
        st.caption(f"{selection['document']}@v{selection['version']} · SHA-256: {selection['digest']}")
    with st.expander("Preview a local draft"):
        st.caption("Text only, up to 128 KiB. Drafts are not saved or added to searchable evidence.")
        draft = st.file_uploader("Draft runbook", type=["txt", "md", "html"], max_upload_size=1)
        if draft is not None:
            try:
                st.text(preview_upload(draft.name, draft.read(128 * 1024 + 1)))
            except ValueError as exc:
                st.error(str(exc))
    scope = st.checkbox("Restrict lookup to the selected runbook") if catalog else False
    query = st.text_input("Test retrieval", max_chars=2000)
    if query.strip():
        hits = desk.lookup(query, selection["document"] if scope else None)
        if not hits:
            st.info("No matching evidence.")
        for hit in hits:
            with st.expander(hit["citation"]):
                st.text(hit["excerpt"])


def analytics(desk, principal):
    st.title("Support analytics")
    st.caption("Your demo session only. Counts reflect saved tickets, not model benchmarks.")
    tickets = pd.DataFrame(desk.tickets.list(principal))
    if tickets.empty:
        st.info("Create a ticket to see its impact and history here.")
        return
    a, b, c = st.columns(3)
    a.metric("Tickets", len(tickets))
    b.metric("Resolved", f"{tickets.status.eq('resolved').mean():.0%}")
    c.metric("Escalated at least once", f"{tickets.team.ne('Unassigned').mean():.0%}")
    for title, column in (("Suggested categories", "category"), ("Priority by reported impact", "priority")):
        st.subheader(title)
        st.bar_chart(tickets[column].value_counts())
    st.subheader("Open workload by team")
    st.dataframe(tickets.loc[tickets.status.ne("resolved"), "team"].value_counts().rename("Tickets"))
    timeline = pd.DataFrame(desk.tickets.timeline(principal))
    if not timeline.empty:
        created = timeline[timeline.description.eq("Created")].set_index("ticket_id").created
        resolved = timeline[timeline.description.eq("Resolved by requester")].set_index("ticket_id").created
        durations = (resolved - created).dropna()
        if not durations.empty:
            st.metric("Mean time to resolution", f"{durations.dt.total_seconds().mean()/60:.1f} min")
        if not created.empty:
            st.subheader("Tickets opened per day")
            st.bar_chart(created.dt.date.value_counts().sort_index())


def model_performance():
    st.title("ML model performance")
    reports = {"TF-IDF / logistic regression": "baseline.json", "Fine-tuned BERT-Tiny": "bert.json"}
    label = st.selectbox("Classifier", list(reports))
    data = json.loads((ARTIFACTS / reports[label]).read_text(encoding="utf-8"))
    scores = data["metrics"]
    st.caption(f"{label} · {data['train_rows_retained']} training tickets · "
               f"{data['unchanged_test_rows']} held-out tickets")
    a, b, c = st.columns(3)
    a.metric("Macro-F1", f"{scores['macro avg']['f1-score']:.3f}")
    b.metric("Weighted F1", f"{scores['weighted avg']['f1-score']:.3f}")
    c.metric("Batch latency per ticket", f"{data['batch_ms_per_ticket']:.3f} ms")
    st.dataframe(pd.DataFrame({label: scores[label] for label in data["labels"]}).T)
    st.subheader("Confusion matrix")
    st.caption("Rows: actual category. Columns: predicted category.")
    st.dataframe(pd.DataFrame(data["confusion_matrix"], index=data["labels"], columns=data["labels"]))
    st.write("Neither classifier met the 0.85 macro-F1 target. The smaller, faster baseline remains the optional suggestion model.")


def evaluation(desk, principal):
    st.title("Evaluation and observability")
    contracts = json.loads((ARTIFACTS / "contracts.json").read_text(encoding="utf-8"))
    workflow = json.loads((ARTIFACTS / "workflow.json").read_text(encoding="utf-8"))
    quality = json.loads((ARTIFACTS / "answer_quality.json").read_text(encoding="utf-8"))
    routing = json.loads((ARTIFACTS / "routing.json").read_text(encoding="utf-8"))
    a, b, c = st.columns(3)
    a.metric("Lifecycle checks passed", f"{contracts['passed']}/{contracts['total']}")
    b.metric("Offline workflow checks passed", f"{workflow['passed']}/{workflow['total']}")
    c.metric("Local model reference checks passed", f"{quality['correct']}/{quality['total']}")
    st.caption(f"Source-supported quotes: {quality['supported_cited_answers']}/{quality['cited_answers']}. "
               "An exact quote can still be irrelevant to the question.")
    st.write(f"Proposed escalation teams: {routing['correct']}/{routing['total']} correct on fictional intakes. "
             f"{routing['pending']}/{routing['total']} proposals waited for approval.")
    report = json.loads((ARTIFACTS / "retrieval.json").read_text(encoding="utf-8"))
    st.caption(report["fixture"])
    st.dataframe(pd.DataFrame({k: {m: v for m, v in values.items() if m != "cases"}
                               for k, values in report["modes"].items()}).T)
    mode = st.selectbox("Inspect query results", list(report["modes"]))
    st.dataframe(report["modes"][mode]["cases"])
    runs = desk.tickets.tool_runs(principal)
    if runs:
        st.subheader("Recent tool executions")
        succeeded = sum(run["outcome"] == "ok" for run in runs)
        st.caption(f"{succeeded}/{len(runs)} registered calls succeeded in this session's recent history.")
        st.dataframe(runs)
    st.subheader("This session's completed turns")
    turns = desk.tickets.transcript(principal)
    if turns:
        st.dataframe([{"Tool": t["tool"], "Provider": t.get("provider", "deterministic"),
                       "Inference": t.get("provider_status", "not invoked"),
                       "Tool outcome": t.get("tool_status", "not recorded"), "Turn (ms)": t.get("elapsed_ms"),
                       "Sources": len(t["citations"])}
                      for t in turns])
    else:
        st.info("No completed turns yet.")


def architecture(desk):
    st.title("System architecture")
    st.graphviz_chart("""digraph {
      rankdir=LR;
      Streamlit -> Support; FastAPI -> Support; Support -> LangGraph;
      LangGraph -> Runbooks; LangGraph -> Fixtures;
      Runbooks -> EvidenceSelector; Support -> TicketStore;
      TicketStore -> SQL; }""")
    st.write("Both frontends call the same service. LangGraph chooses a bounded read-only action. "
             "The evidence selector can quote source text but cannot authorize writes. "
             "Ticket ownership, idempotency and escalation consent are enforced in database transactions.")
    st.caption(f"Active retrieval: {desk.mode}. Ticket and chat storage: {desk.tickets.engine.dialect.name}.")
