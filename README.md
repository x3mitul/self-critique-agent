# Self-Critique Coding Agent

An iterative multi-agent system that generates and refines Python code using execution feedback and critic reviews. Built with LangGraph, the pipeline orchestrates a Coder, a Critic, and an Execution Sandbox to automate the edit-compile-test cycle.

## Architecture & Workflow

```
User Prompt ──> Coder Agent ──> Executor Sandbox ──> Critic Agent ──> Final Code
                    ^                                    │
                    └─────────── (loop N rounds) ────────┘
```

1. **Coder**: Generates the initial Python implementation.
2. **Executor**: Executes the code locally to catch runtime errors and test outcomes.
3. **Critic**: Evaluates execution outputs and code structure across functional correctness and edge cases.
4. **Revision**: If issues are found, the Coder updates the code based on the Critic's suggestions and re-runs.

## Project Structure

```
self-critique-agent/
├── app.py                   # Streamlit web interface
├── orchestrator.py          # Agent definitions and pipeline orchestrator

├── config.py                # Configuration and LLM settings
├── main.py                  # CLI entry point
├── requirements.txt         # Package dependencies
├── .env.example             # Configuration template
└── prompts/                 # Prompt templates
    ├── coding_prompt.txt
    ├── critique_prompt.txt
    ├── revision_prompt.txt
    └── synthesize_prompt.txt
```

## Getting Started

### 1. Installation

Clone the repository and install the dependencies:

```bash
pip install -r requirements.txt
```

### 2. Configuration

Copy the example environment file and configure your API keys:

```bash
cp .env.example .env
```

Edit `.env` to set your `GOOGLE_API_KEY`, `OPENAI_API_KEY`, or other supported LLM provider keys.

### 3. Usage

#### Streamlit Web Interface (Recommended)
```bash
streamlit run app.py
```

#### Command Line Interface (CLI)
```bash
python main.py --problem "Write a function to check if a number is prime"
python main.py --problem "Implement binary search" --rounds 3
```

## Configuration Options

Configure the following variables in your `.env` file to customize behavior:

| Variable | Default | Description |
|----------|---------|-------------|
| `LLM_PROVIDER` | `google` | LLM provider (`google`, `openai`, `deepseek`, `huggingface`) |
| `MODEL_NAME` | `gemini-2.5-flash` | LLM model name |
| `TEMPERATURE` | `0.2` | Generation temperature |
| `MAX_REVISIONS` | `2` | Maximum correction rounds |
| `EXECUTION_TIMEOUT` | `10` | Sandbox timeout limit in seconds |
