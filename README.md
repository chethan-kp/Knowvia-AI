
# Knowvia AI

An AI-powered knowledge assistant that allows businesses to interact with their website and document knowledge through intelligent conversations.

## Overview

Knowvia AI is a full-stack AI application built using React, FastAPI and Retrieval-Augmented Generation (RAG).

It enables businesses to add their knowledge sources, retrieve relevant information and provide AI-powered responses through a chat interface and an embeddable website widget.

## Key Features

- **Business Management:** Create and manage business workspaces.
- **Authentication:** Secure user registration and login using JWT.
- **Website Ingestion:** Extract knowledge from website content.
- **Document Upload:** Upload PDF, DOCX and TXT documents.
- **Text Processing:** Extract, clean and split content into chunks.
- **Semantic Search:** Generate embeddings and retrieve relevant information.
- **AI Chat:** Generate context-aware answers using Groq LLM.
- **Conversation History:** Store and manage previous conversations.
- **Analytics Dashboard:** View knowledge and chat-related analytics.
- **Embeddable Chat Widget:** Integrate the AI assistant into websites.
- **Security:** Apply input validation, file validation and website URL security checks.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | React.js, Vite |
| Styling | Tailwind CSS |
| Backend | Python, FastAPI |
| Database | SQLite (local development) |
| ORM | SQLAlchemy |
| LLM | Groq API |
| LLM Model | Configurable through environment variables |
| Vector Database | ChromaDB |
| Embeddings | Sentence Transformers |
| RAG | Retrieval-based knowledge processing |
| Authentication | JWT |
| Testing | Pytest |
| Version Control | Git, GitHub |

## Architecture

```text
                  User
                   |
                   v
             React Frontend
                   |
                   v
              FastAPI API
                   |
        +----------+----------+
        |          |          |
        v          v          v
   Authentication  Knowledge  Chat
                    |
                    v
             Document / Website
                 Processing
                    |
                    v
              Text Chunking
                    |
                    v
              Embeddings
                    |
                    v
                ChromaDB
                    |
                    v
             Relevant Retrieval
                    |
                    v
                 Groq LLM
                    |
                    v
              AI Response
```

## Project Structure

```text
Knowvia-AI/
|
|-- backend/
|   |-- app/
|   |   |-- api/
|   |   |-- core/
|   |   |-- db/
|   |   |-- models/
|   |   |-- schemas/
|   |   |-- services/
|   |   |-- main.py
|   |-- tests/
|   |-- requirements.txt
|   |-- requirements-dev.txt
|
|-- frontend/
|   |-- public/
|   |-- src/
|   |   |-- components/
|   |   |-- services/
|   |   |-- App.jsx
|   |   |-- Dashboard.jsx
|   |-- widget-src/
|   |-- package.json
|
|-- .env.example
|-- .gitignore
|-- README.md
```

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/chethan-kp/Knowvia-AI.git
cd Knowvia-AI
```

### 2. Configure environment variables

```powershell
Copy-Item .env.example .env
```

Open `.env` and configure the required Groq API key and other application settings.

Never upload your actual `.env` file or API keys to GitHub.

### 3. Set up the backend

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements-dev.txt
cd ..
```

### 4. Start the backend

From the project root:

```powershell
.\backend\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --app-dir backend
```

Backend: http://127.0.0.1:8000

API documentation: http://127.0.0.1:8000/docs

### 5. Set up the frontend

Open another terminal:

```powershell
cd frontend
npm.cmd install
npm.cmd run dev
```

Frontend: http://localhost:5173

## Running Tests

Run the backend test suite from the project root:

```powershell
.\backend\.venv\Scripts\python.exe -m pytest .\backend\tests -q
```

## Current Project Status

- Backend development and integration completed.
- React frontend implemented.
- Website and document knowledge processing implemented.
- RAG-based chat functionality implemented.
- Embeddable chat widget implemented.
- 226 backend tests passing.
- Source code maintained on GitHub.

## Repository

GitHub: https://github.com/chethan-kp/Knowvia-AI

---

Developed as a full-stack AI project using Python, React and Retrieval-Augmented Generation.
