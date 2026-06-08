"""Orchestrator pipeline using LangGraph for structured code generation, execution, and critique."""

import os
import sys
import re
import subprocess
from typing import TypedDict, List, Dict, Any, Literal
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage
from langgraph.graph import StateGraph, END

from config import get_llm, MAX_REVISIONS

# ── Schemas ───────────────────────────────────────────────────

class CritiqueReview(BaseModel):
    """Structured code review evaluation."""
    quality_score: int = Field(
        description="Quality score of the code from 1 to 10, where 10 is perfect."
    )
    issues_found: bool = Field(
        description="True if the code has logic bugs, syntax errors, or fails requirements. False if it is complete and correct."
    )
    critique: str = Field(
        description="Specific critique or issues found. Explain what the issue is, why it matters, and how to fix it."
    )

class CritiqueState(TypedDict):
    quality_score: int
    issues_found: bool
    critique: str

class State(TypedDict):
    problem: str
    code: str
    critique: CritiqueState
    execution_result: str
    revisions_left: int
    chat_history: List[Dict[str, Any]]

def load_prompt(filename: str) -> str:
    path = os.path.join(os.path.dirname(__file__), "prompts", filename)
    with open(path, "r") as f:
        return f.read()

def extract_code(text: str) -> str:
    pattern = r"```python\s*(.*?)\s*```"
    match = re.search(pattern, text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text.strip()

# ── Nodes ──────────────────────────────────────────────────────

def coder_node(state: State) -> Dict[str, Any]:
    llm = get_llm()
    chat_history = list(state.get("chat_history", []))

    if not state.get("code"):
        # Initial code generation
        system_prompt = load_prompt("coding_prompt.txt")
        human_content = f"Please solve the following problem:\n{state['problem']}"
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_content)
        ]
    else:
        # Revision loop
        system_prompt = load_prompt("revision_prompt.txt")
        critique_text = state["critique"]["critique"] if state.get("critique") else ""
        human_content = (
            f"Original Problem:\n{state['problem']}\n\n"
            f"Current Code:\n```python\n{state['code']}\n```\n\n"
            f"Execution Result:\n{state['execution_result']}\n\n"
            f"Critique / Issues Found:\n{critique_text}"
        )
        
        messages = [
            SystemMessage(content=system_prompt),
            HumanMessage(content=human_content)
        ]

    response = llm.invoke(messages)
    code_text = extract_code(response.content)

    chat_history.append({
        "role": "assistant",
        "name": "Coder",
        "content": response.content
    })

    return {
        "code": code_text,
        "chat_history": chat_history
    }

def executor_node(state: State) -> Dict[str, Any]:
    chat_history = list(state.get("chat_history", []))
    work_dir = os.path.join(os.getcwd(), "workspace")
    os.makedirs(work_dir, exist_ok=True)
    
    file_path = os.path.join(work_dir, "tmp_code.py")
    with open(file_path, "w") as f:
        f.write(state["code"])
        
    env = os.environ.copy()
    env["PATH"] = os.path.dirname(sys.executable) + os.path.pathsep + env.get("PATH", "")

    # 1. Subprocess execution
    try:
        res = subprocess.run(
            [sys.executable, file_path],
            capture_output=True,
            text=True,
            timeout=10,
            env=env
        )
        stdout = res.stdout
        stderr = res.stderr
        exitcode = res.returncode
    except subprocess.TimeoutExpired as e:
        stdout = getattr(e, "stdout", "") or ""
        stderr = getattr(e, "stderr", "") or "Execution timed out (10s timeout)"
        exitcode = 1

    # 2. Static Analysis Lint check
    try:
        lint_res = subprocess.run(
            [sys.executable, "-m", "pylint", "--errors-only", file_path],
            capture_output=True,
            text=True,
            timeout=5,
            env=env
        )
        pylint_output = lint_res.stdout + lint_res.stderr
    except Exception as e:
        pylint_output = f"Failed to run pylint: {str(e)}"

    result_str = f"Exit code: {exitcode}\n"
    if stdout:
        result_str += f"Stdout:\n{stdout}\n"
    if stderr:
        result_str += f"Stderr:\n{stderr}\n"
    
    # Strip paths from pylint logs to look cleaner
    clean_pylint = pylint_output.replace(file_path, "tmp_code.py").strip()
    if clean_pylint:
        result_str += f"\nStatic Analysis Issues (Pylint):\n{clean_pylint}\n"

    chat_history.append({
        "role": "user",
        "name": "Executor",
        "content": f"Code execution results:\n{result_str}"
    })

    return {
        "execution_result": result_str,
        "chat_history": chat_history
    }

def critic_node(state: State) -> Dict[str, Any]:
    llm = get_llm()
    # Bind CritiqueReview Pydantic schema to the model
    structured_llm = llm.with_structured_output(CritiqueReview)
    chat_history = list(state.get("chat_history", []))
    
    system_prompt = load_prompt("critique_prompt.txt")
    human_content = (
        f"Problem Statement:\n{state['problem']}\n\n"
        f"Generated Code:\n```python\n{state['code']}\n```\n\n"
        f"Execution Result:\n{state['execution_result']}"
    )

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=human_content)
    ]

    response = structured_llm.invoke(messages)
    
    # Create the structured critique dict state
    critique_state: CritiqueState = {
        "quality_score": response.quality_score,
        "issues_found": response.issues_found,
        "critique": response.critique
    }

    # Format the critique output as Markdown text to keep CLI/Web UI logs readable
    formatted_critique = (
        f"### Quality Score\n{response.quality_score}/10\n\n"
        f"### Issues Found\n{'YES' if response.issues_found else 'NO'}\n\n"
        f"### Critique\n{response.critique}"
    )

    chat_history.append({
        "role": "assistant",
        "name": "Critic",
        "content": formatted_critique
    })

    return {
        "critique": critique_state,
        "chat_history": chat_history,
        "revisions_left": state["revisions_left"] - 1
    }

# ── Router ─────────────────────────────────────────────────────

def router(state: State) -> Literal["coder", "end"]:
    critique = state.get("critique")
    
    # If no critique was set, end the graph run
    if not critique:
        return "end"
        
    # If no issues were found, end the execution graph
    if not critique.get("issues_found", True):
        return "end"

    # If maximum round revision limit has been exhausted, terminate
    if state["revisions_left"] <= 0:
        return "end"

    return "coder"

# ── Graph Building ─────────────────────────────────────────────

def build_graph() -> StateGraph:
    builder = StateGraph(State)
    
    builder.add_node("coder", coder_node)
    builder.add_node("executor", executor_node)
    builder.add_node("critic", critic_node)
    
    builder.set_entry_point("coder")
    
    builder.add_edge("coder", "executor")
    builder.add_edge("executor", "critic")
    
    builder.add_conditional_edges(
        "critic",
        router,
        {
            "coder": "coder",
            "end": END
        }
    )
    
    return builder.compile()

# ── Run Interface ──────────────────────────────────────────────

def run_pipeline(problem: str, max_revisions: int | None = None) -> dict:
    """Run the LangGraph self-critique pipeline for a given problem."""
    max_rev = max_revisions if max_revisions is not None else MAX_REVISIONS
    
    workflow = build_graph()
    
    initial_state = {
        "problem": problem,
        "code": "",
        "critique": None,
        "execution_result": "",
        "revisions_left": max_rev,
        "chat_history": []
    }
    
    final_state = workflow.invoke(initial_state)
    
    # Construct final output dictionary
    final_critique = final_state.get("critique")
    summary_text = (
        final_critique.get("critique", "No critique summary provided.")
        if isinstance(final_critique, dict)
        else str(final_critique)
    )
    
    return {
        "problem": problem,
        "chat_history": final_state["chat_history"],
        "summary": summary_text
    }
