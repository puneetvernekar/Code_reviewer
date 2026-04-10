# Bug Analyzer — Multi-Agent Bug Analysis Pipeline

> Feed it a bug report + logs + a repo, and it diagnoses the issue, writes a reproduction script, and proposes a fix.

## What it does

- Indexes your Python codebase into a FAISS vector store using Cohere embeddings
- Runs a 3-agent pipeline: **Diagnosis → Reproduction → Fix Planner**
- Each agent uses RAG (retrieval-augmented generation) to pull relevant source code from the index
- Outputs a structured report with root cause, repro script, patch plan and risk assessment

## How it works

1. Python files from the target repo are embedded via Cohere and stored in FAISS
2. **Diagnosis Agent** parses the bug report + logs → extracts error signatures, stack traces, failure surface, severity, and ranked hypotheses
3. **Reproducer Agent** queries the index for relevant code, then generates a self-contained reproduction script (optionally executes it)
4. **Fix Planner Agent** combines diagnosis + reproduction output + retrieved code → proposes root cause, patch steps, validation steps and a risk assessment
5. A formatted report is printed to the terminal and saved to `bug_analysis_report.txt`

### Flow

```mermaid
graph TD
    BugReport[Bug Report] --> Diag[Diagnosis Agent]
    Logs[Log File] --> Diag
    Repo[Repository] --> Index[Cohere Embeddings + FAISS]
    Index --> Repro[Reproducer Agent]
    Index --> Fix[Fix Planner Agent]
    Diag --> Repro
    Repro --> Fix
    Fix --> Report[Bug Analysis Report]
```

## Project structure

```
Code_Context/
├── main.py                          # CLI entry point — runs the full pipeline
├── bug_analyzer/                    # core package
│   ├── config.py                    # loads settings from .env
│   ├── models.py                    # dataclasses for agent outputs
│   ├── utils.py                     # LLM wrapper, JSON extraction, repo indexing
│   ├── orchestrator.py              # chains the 3 agents together
│   └── agents/
│       ├── diagnosis_agent.py       # triage + log analysis
│       ├── reproducer_agent.py      # repro script generation & execution
│       └── fix_planner_agent.py     # root cause + patch plan
├── code_reviewer/                   # RAG retrieval layer (shared)
│   ├── config.py                    # env vars, embedding model, FAISS paths
│   ├── embeddings.py                # Cohere embedding generation with retry
│   ├── index.py                     # FAISS index + metadata management
│   └── search.py                    # semantic search over indexed code
├── examples/
│   ├── sample_bug_report.txt        # example bug report input
│   ├── sample_logs.txt              # example log file input
│   └── sample_repo/                 # example target repo with a known bug
│       ├── app.py
│       └── cart.py
├── .env.example                     # sample config — copy to .env
├── requirements.txt                 # pip install -e .[dev]
└── pyproject.toml                   # package metadata and tooling
```

## Setup

1. Copy `.env.example` to `.env` and add your Cohere API key
2. Install dependencies:
   ```
   pip install -e .[dev]
   ```

## Usage

Run with defaults from `.env`:
```
python main.py
```

Or specify paths explicitly:
```
python main.py --repo ./myproject --bug-report bug.txt --logs app.log
```

Add `--execute-reproduction` to actually run the generated repro script.

The report is saved automatically to `bug_analysis_report.txt` in the project directory.

## Key dependencies

- **cohere** — embeddings + LLM chat
- **faiss-cpu** — vector similarity search
- **numpy** — array operations
- **python-dotenv** — .env file loading
- **tenacity** — retry logic for API calls

## Notes

- The sample repo in `examples/sample_repo/` has an intentional bug (missing null check on discount lookup) for testing the pipeline
- `.env` must contain a valid `COHERE_API_KEY` for anything to work
- The FAISS index and `metadata.npy` are regenerated on each run


