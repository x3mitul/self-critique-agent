"""Streamlit web interface for the code generation and critique pipeline."""

import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import streamlit as st
import threading
from sys import stdout
from io import StringIO
from orchestrator import run_pipeline

# Page Configuration
st.set_page_config(
    page_title="Self-Critique Code Generator",
    page_icon="💻",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom Styling
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
    .stApp { font-family: 'Inter', sans-serif; }
    .main-header {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        color: white;
        text-align: center;
    }
    .main-header h1 { font-size: 2.2rem; font-weight: 700; margin: 0 0 0.5rem 0; color: white; }
    .main-header p { font-size: 1.1rem; opacity: 0.9; margin: 0; color: #e8e8ff; }
    div.stButton > button {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white;
        border: none;
        border-radius: 10px;
        padding: 0.75rem 2rem;
        font-weight: 600;
        font-size: 1rem;
        transition: all 0.3s ease;
    }
    div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 20px rgba(16, 185, 129, 0.4);
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="main-header">
    <h1>Self-Critique Code Generator</h1>
    <p>Iterative code generation, execution, and correction</p>
</div>
""", unsafe_allow_html=True)

# Sidebar Settings & Examples
with st.sidebar:
    st.markdown("### Settings")
    max_rounds = st.slider("Max Revision Rounds", 0, 5, 2)

    st.divider()
    st.markdown("### Example Problems")
    examples = [
        "Write a Python function to check if a string is a valid palindrome, ignoring spaces and punctuation.",
        "Implement Dijkstra's shortest path algorithm.",
        "Write a script that creates a file called 'hello.txt' with the word 'Hello World' in it, then reads it and prints 'It worked!' if successful.",
    ]
    for i, ex in enumerate(examples):
        if st.button(f"Example {i+1}", key=f"ex_{i}", use_container_width=True):
            st.session_state["problem_input"] = ex

    st.divider()
    st.markdown(
        "### How It Works\n"
        "1. **Coder Agent**: Generates the Python implementation.\n"
        "2. **Executor Agent**: Runs the code in a local sandbox workspace.\n"
        "3. **Critic Agent**: Reviews code for bugs, edge cases, and compliance.\n"
        "4. **Manager**: Loops until the criteria are met or the round limit is reached."
    )

# Problem Input
problem = st.text_area(
    "Describe your coding problem",
    value=st.session_state.get("problem_input", ""),
    height=120,
    placeholder="e.g., Write a Python function implementing binary search...",
)

run_button = st.button("Generate & Refine Code", type="primary", use_container_width=True)

# Execution Pipeline
if run_button and problem.strip():
    st.divider()
    
    with st.spinner("Executing review and correction loops..."):
        try:
            result = run_pipeline(problem.strip(), max_rounds)
            st.success("Pipeline execution complete!")
            
            st.markdown("## Conversation History")
            for msg in result.get("chat_history", []):
                role = msg.get("role", "assistant")
                name = msg.get("name", role)
                content = msg.get("content", "")
                
                if not content:
                    continue
                    
                with st.chat_message(role, avatar="user" if name == "Coder" else "assistant"):
                    st.markdown(f"**{name}**")
                    st.markdown(content)
                    
            st.divider()
            st.markdown("## Summary")
            st.info(result.get("summary", "No summary provided."))
            
        except Exception as e:
            st.error(f"Pipeline error: {e}")
            st.stop()

elif run_button:
    st.warning("Please enter a coding problem first.")

