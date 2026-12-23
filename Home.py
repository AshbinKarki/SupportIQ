"""Local, session-isolated offline support desk."""
from uuid import uuid4

import streamlit as st

import dashboards
from support import Support
from triage import IMPACT_PRIORITY

st.set_page_config(page_title="SupportIQ · Support desk", layout="wide")


@st.cache_resource
def backend():
    return Support()


desk = backend()
state = st.session_state
if "principal" not in state:
    state.principal = desk.tickets.new_session()
    state.turn_id = str(uuid4())
    state.request_id = str(uuid4())

st.sidebar.title("SupportIQ")
view = st.sidebar.radio("Workspace", ["Support chat", "My tickets", "Overview", "Knowledge base",
                                      "Support analytics", "Model performance", "Evaluation", "Architecture"])
st.sidebar.caption(f"Fictional company runbooks · {desk.mode} retrieval · local demo")
if view == "Support chat":
    st.title("Support chat")
    st.caption("Describe an issue, or use /create followed by a summary, /ticket ID, /escalate ID, /account, /diagnostics or /similar followed by a summary.")
    if question := st.chat_input("Ask about your IT issue", max_chars=2000):
        desk.chat(state.principal, state.turn_id, question)
        state.turn_id = str(uuid4())
    turns = desk.tickets.transcript(state.principal)
    if not turns:
        st.write("Try asking “Is the VPN down?” or “What should I do about an unexpected MFA prompt?”")
    for turn in turns:
        st.chat_message("user").text(turn["question"])
        reply = turn["answer"]
        if turn["citations"]:
            reply += "\n\nSource: " + ", ".join(turn["citations"])
        if turn.get("provider_status"):
            reply += "\nInference: " + turn["provider"] + " · " + turn["provider_status"]
        trace = turn["tool"]
        if "elapsed_ms" in turn:
            trace += f" · {turn['tool_status']} · turn {turn['elapsed_ms']:.1f} ms"
        st.chat_message("assistant").text(reply + "\nTool: " + trace)
elif view == "My tickets":
    st.title("My tickets")
    with st.form("new", clear_on_submit=True):
        subject = st.text_input("Issue summary", max_chars=240)
        impact = st.selectbox("Reported impact", list(IMPACT_PRIORITY))
        if st.form_submit_button("Create ticket") and subject.strip():
            desk.tickets.create(state.principal, state.request_id, subject, impact)
            state.request_id = str(uuid4())
            st.success("Ticket created")
    records = desk.tickets.list(state.principal)
    if not records:
        st.info("No tickets in this session.")
    search = st.text_input("Find a ticket by summary or ID", max_chars=240).strip().casefold()
    for ticket in records:
        if search not in ticket["subject"].casefold() and search not in ticket["id"]:
            continue
        with st.expander(f"{ticket['subject']} · {ticket['status']}"):
            st.code(ticket["id"])
            st.caption(f"Suggested category: {ticket['category']} · Priority: {ticket['priority']} · Team: {ticket['team']}")
            st.write(" → ".join(desk.tickets.history(state.principal, ticket["id"])))
            if ticket["status"] != "resolved" and st.button("Mark resolved", key=ticket["id"]):
                desk.tickets.resolve(state.principal, ticket["id"])
                st.rerun()
            approval = desk.tickets.approval_status(state.principal, ticket["id"])
            if approval:
                st.caption(f"Escalation: {approval['state']} · {approval['team']}")
                if approval["state"] == "pending":
                    for action in ("approve", "decline"):
                        if st.button(action.title() + " escalation", key=action + ticket["id"]):
                            desk.tickets.escalation(state.principal, ticket["id"], action)
                            st.rerun()
            elif ticket["status"] == "open" and st.button("Request escalation", key="ask" + ticket["id"]):
                desk.tickets.escalation(state.principal, ticket["id"])
                st.rerun()
elif view == "Overview":
    dashboards.overview()
elif view == "Knowledge base":
    dashboards.knowledge_base(desk)
elif view == "Support analytics":
    dashboards.analytics(desk, state.principal)
elif view == "Model performance":
    dashboards.model_performance()
elif view == "Evaluation":
    dashboards.evaluation(desk, state.principal)
else:
    dashboards.architecture(desk)
