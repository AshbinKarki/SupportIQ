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
    state.messages = []
    state.request_id = str(uuid4())

st.sidebar.title("SupportIQ")
view = st.sidebar.radio("Workspace", ["Support chat", "My tickets"])
st.sidebar.caption("Offline demo · fictional company runbooks. No model or external service is called.")
if view == "Support chat":
    st.title("Support chat")
    st.caption("Describe your IT issue to find matching runbook excerpts.")
    if question := st.chat_input("Ask about your IT issue", max_chars=2000):
        turn = desk.workflow.invoke({"question": question, "previous_topic": state.get("topic", "")})
        state.topic = turn["topic"]
        state.messages.append(("user", question))
        reply = turn["answer"]
        if turn["citations"]:
            reply += "\n\nSource: " + ", ".join(turn["citations"])
        reply += "\nTool: " + turn["tool"]
        state.messages.append(("assistant", reply))
    for role, message in state.messages:
        st.chat_message(role).text(message)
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
            if ticket["status"] == "open" and st.button("Mark resolved", key=ticket["id"]):
                desk.tickets.resolve(state.principal, ticket["id"])
                st.rerun()
