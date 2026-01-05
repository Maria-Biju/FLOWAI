
from dotenv import load_dotenv, find_dotenv

load_dotenv(find_dotenv())

from llm_agent import plan_workflow
import streamlit as st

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
