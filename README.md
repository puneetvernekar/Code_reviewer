# 🤖 Code_Reviewer: AI-Powered Code Retrieval & Assistance

> A compact RAG system that combines codebase search with Cohere-powered AI answers.

## ✨ What is Code_Reviewer?

Code_Reviewer is a retrieval-augmented assistant for code projects.
It creates semantic embeddings of your code, stores them in FAISS, and uses those embeddings to find relevant code when a question is asked.

## 🔧 What it does

- Indexes your codebase using Cohere embeddings
- Stores vectors in a FAISS search index for fast similarity retrieval
- Monitors your code directory for file changes
- Finds the most relevant code snippets for a query
- Uses Cohere chat to generate answers based on retrieved code context
- Supports both a UI and CLI integration point

## 🧠 How it works

1. Source files are read from the configured watch directory
2. Code content is chunked and converted into embeddings
3. Embeddings are normalized and added into the FAISS vector database
4. Metadata is stored alongside each indexed snippet
5. Incoming queries are converted into embeddings
6. FAISS retrieves the nearest code vectors by similarity
7. Retrieved code context is sent to Cohere for response generation

### Pictorial flow

```mermaid
graph TD
    CodeFiles[Code Files] --> Monitor[File Monitor]
    Monitor --> Embeddings[Cohere Embeddings]
    Embeddings --> FAISS[FAISS Vector DB]
    UserQuery[User Query] --> Search[Semantic Search]
    FAISS --> Search
    Search --> Context[Retrieved Code Context]
    Context --> Chat[Cohere Chat API]
    Chat --> Response[AI Answer]
```

## 📁 Architecture

```
Code_Reviewer/
├── code_reviewer/              # Core package
│   ├── config.py               # Load env and settings
│   ├── embeddings.py           # Generate Cohere vectors
│   ├── index.py                # Manage FAISS index
│   ├── search.py               # Search index for matches
│   ├── monitor.py              # Watch files and trigger reindex
│   └── prompt_flow.py          # Orchestrate RAG requests
├── app.py                      # Streamlit interface
├── main.py                     # Indexing and monitoring runner
├── scripts/                    # Helper scripts
├── tests/                      # Validation tests
├── example.env                 # Sample configuration
├── .env                        # Local configuration file
├── requirements.txt            # Runtime dependencies
└── pyproject.toml              # Package metadata and tooling
```

## ✅ Main features

- **Semantic code search**: Finds code that matches intent, not only keywords
- **Vectorized indexing**: Uses FAISS for fast nearest-neighbor lookup
- **Real-time updates**: Reacts to source changes and refreshes the index
- **Cohere integration**: Uses Cohere for embeddings and chat-based responses
- **Context-aware answers**: Returns responses grounded in actual project code
- **Modular design**: Clean separation of config, indexing, search, monitoring, and response orchestration

## 🔍 Key components

- `code_reviewer/config.py`: Loads environment config and index settings
- `code_reviewer/embeddings.py`: Creates embeddings from code text
- `code_reviewer/index.py`: Builds and updates the FAISS vector store
- `code_reviewer/search.py`: Searches the index for relevant snippets
- `code_reviewer/monitor.py`: Watches files and triggers reindexing
- `code_reviewer/prompt_flow.py`: Packages search results into a Cohere prompt
- `app.py`: Provides a chat-like interface for questions
- `main.py`: Runs indexing and monitoring in the background

## 💡 Conceptual usage

- Ask questions about how the code works
- Retrieve relevant implementation snippets
- Get AI-assisted suggestions grounded in your codebase
- Verify project structure and logic through natural-language queries

## 📌 Notes

- `example.env` is a template for configuration
- `.env` is the actual local config consumed by the app
- `requirements.txt` is used for dependency installation
- `pyproject.toml` defines the package, dependencies, and tooling


