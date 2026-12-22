"""Local, session-isolated offline support desk."""
from uuid import uuid4

import streamlit as st

from support import Support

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
view = st.sidebar.radio("Workspace", ["Support chat", "My tickets"])
st.sidebar.caption(f"Fictional company runbooks · {desk.mode} retrieval · local demo")
if view == "Support chat":
    st.title("Support chat")
    st.caption("Describe your IT issue to find matching runbook excerpts.")
    if question := st.chat_input("Ask about your IT issue", max_chars=2000):
        desk.chat(state.principal, state.turn_id, question)
        state.turn_id = str(uuid4())
    for turn in desk.tickets.transcript(state.principal):
        st.chat_message("user").text(turn["question"])
        reply = turn["answer"]
        if turn["citations"]:
            reply += "\n\nSource: " + ", ".join(turn["citations"])
        if turn.get("provider_status"):
            reply += "\nInference: " + turn["provider"] + " · " + turn["provider_status"]
        st.chat_message("assistant").text(reply + "\nTool: " + turn["tool"])
else:
    st.title("My tickets")
    with st.form("new", clear_on_submit=True):
        subject = st.text_input("Issue summary", max_chars=240)
        if st.form_submit_button("Create ticket") and subject.strip():
            desk.tickets.create(state.principal, state.request_id, subject)
            state.request_id = str(uuid4())
            st.success("Ticket created")
    records = desk.tickets.list(state.principal)
    if not records:
        st.info("No tickets in this session.")
    for ticket in records:
        with st.expander(f"{ticket['subject']} · {ticket['status']}"):
            st.code(ticket["id"])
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
