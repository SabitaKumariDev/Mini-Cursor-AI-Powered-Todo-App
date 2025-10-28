# 🧠 Mini-Cursor: AI-Powered Todo App

An AI-driven productivity tool that transforms plain-English commands into structured, actionable tasks.  
Built with **FastAPI (Python)** and **React (Vite + TypeScript)**, this project demonstrates how to **create, build, and use your own AI tool** — inspired by my [Medium article](https://medium.com/@sabita2025/how-to-build-create-and-use-your-own-ai-tool-84b0f0612eb0).

---

## 🎥 Demo Video

[▶ Watch: Mini-Cursor AI-Powered Todo App (YouTube)](https://youtu.be/S9fIG6Lgt-g)

---

## ✨ Features

- 🗣️ **Natural Language Input** – Convert free-form text into structured todos.
- ⚙️ **AI-Powered Expansion** – Generates subtasks, priorities, and due dates.
- ⚡ **Full-Stack Architecture** – FastAPI backend with React frontend.
- 🧠 **Provider-Agnostic AI** – Works with OpenAI, Ollama, or any OpenAI-compatible model.
- 💾 **Local-First Storage** – Tasks saved locally for privacy and speed.
- 🎨 **Minimalist Design** – Focused, distraction-free interface.

---

## 🧩 Tech Stack

| Layer | Tools |
|-------|-------|
| **Frontend** | React, TypeScript, Vite, Tailwind |
| **Backend** | FastAPI, Python 3.10+ |
| **AI Engine** | OpenAI API / Ollama |
| **State Management** | Local state + browser storage |
| **Dev Tools** | npm, uvicorn, virtualenv |

---

## ⚙️ Setup

### Prerequisites
- **Python 3.10+**
- **Node.js 18+** and **npm**
- (Optional) **Git** for version control

### Clone
```bash
git clone https://github.com/SabitaKumariDev/Mini-Cursor-AI-Powered-Todo-App.git
cd Mini-Cursor-AI-Powered-Todo-App

Env files

Create the following files:

server/.env

OPENAI_API_KEY=sk-xxxxxxxxxxxxxxxxxxxxxxxx
AI_BASE_URL=https://api.openai.com/v1
MODEL=gpt-4o-mini

web/.env

VITE_API_URL=http://127.0.0.1:8000

🚀 How to Run (Local Dev)
1) Start the Backend (FastAPI)

cd server
python -m venv .venv
# Windows
. .venv/Scripts/activate
# macOS/Linux
# source .venv/bin/activate

pip install -r requirements.txt
uvicorn app:app --reload --port 8000

Backend will be available at http://127.0.0.1:8000

2) Start the Frontend (React + Vite)

Open a new terminal:
cd web
npm install
npm run dev

Frontend runs at http://localhost:5173

If your API port changes, update web/.env → VITE_API_URL.
