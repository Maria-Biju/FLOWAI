import streamlit as st
from llm_agent import plan_workflow

st.title("FLOWAI - Workflow Automation (MVP)")

st.write("Describe your workflow in plain English and let FLOWAI plan the steps.")

prompt = st.text_area("Workflow description:")

if st.button("Generate Workflow"):
    if not prompt.strip():
        st.warning("Please enter a workflow description.")
    else:
        steps = plan_workflow(prompt)
        st.subheader("Planned Steps")
        for i, step in enumerate(steps, start=1):
            st.write(f"{i}. {step}")
