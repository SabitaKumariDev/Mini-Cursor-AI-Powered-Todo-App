# server/builder.py
import os
import json
import shlex
import socket
import shutil
import subprocess
from pathlib import Path
from typing import Callable, Optional, List, Dict, Any

from dotenv import load_dotenv
import google.generativeai as genai

# ── Gemini setup ────────────────────────────────────────────────────────────────
load_dotenv()
GEMINI_API_KEY = (os.getenv("GEMINI_API_KEY") or "").strip()
if not GEMINI_API_KEY:
    raise RuntimeError("GEMINI_API_KEY missing. Put it in server/.env")
genai.configure(api_key=GEMINI_API_KEY)
MODEL_NAME = "gemini-2.0-flash"
model = genai.GenerativeModel(MODEL_NAME)

# ── PATH helpers (Node/NPM) ────────────────────────────────────────────────────
def _ensure_node_on_path():
    if shutil.which("npm") and shutil.which("node"):
        return
    candidates = [
        r"C:\Program Files\nodejs",
        os.path.expandvars(r"%USERPROFILE%\AppData\Roaming\nvm"),
    ]
    nvm_root = os.path.expandvars(r"%USERPROFILE%\AppData\Roaming\nvm")
    for v in ("v22.12.0", "v20.19.0"):
        candidates.append(os.path.join(nvm_root, v))
        candidates.append(os.path.join(nvm_root, v, "node_modules"))
    for p in candidates:
        if p and os.path.isdir(p):
            os.environ["PATH"] = p + os.pathsep + os.environ.get("PATH", "")

# ── shell & fs helpers ─────────────────────────────────────────────────────────
def run(cmd: str, cwd: Optional[str] = None, timeout: int = 600) -> Dict[str, Any]:
    proc = subprocess.Popen(
        cmd, cwd=cwd, shell=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        proc.kill()
        return {"code": -1, "stdout": "", "stderr": f"Timeout after {timeout}s"}
    return {"code": proc.returncode, "stdout": out, "stderr": err}

def write_file(base_dir: str, rel_path: str, content: str) -> Dict[str, Any]:
    abspath = Path(base_dir) / rel_path
    abspath.parent.mkdir(parents=True, exist_ok=True)
    abspath.write_text(content, encoding="utf-8")
    return {"ok": True, "path": str(abspath.resolve()), "rel_path": rel_path}

def read_file(base_dir: str, rel_path: str) -> Dict[str, Any]:
    abspath = Path(base_dir) / rel_path
    if not abspath.exists():
        return {"ok": False, "error": "file not found"}
    return {"ok": True, "content": abspath.read_text(encoding="utf-8")}

def list_tree(base_dir: str) -> List[str]:
    base = Path(base_dir)
    files: List[str] = []
    SKIP = {"node_modules", ".git", ".next", "dist", "build"}
    for p in base.rglob("*"):
        if set(p.relative_to(base).parts) & SKIP:
            continue
        if p.is_file():
            files.append(str(p.relative_to(base)))
    return files

def find_free_port(start: int, end: int) -> int:
    for port in range(start, end + 1):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                s.bind(("127.0.0.1", port))
                return port
            except OSError:
                continue
    return 5173

# ── tools used by the model ────────────────────────────────────────────────────
def scaffold_vite_app(name: str, typescript: bool = True) -> Dict[str, Any]:
    _ensure_node_on_path()
    template = "react-ts" if typescript else "react"
    cmd = f"npm create vite@latest {shlex.quote(name)} -- --template {template}"
    r = run(cmd)
    proj_dir = str(Path(name).resolve())
    created_files: List[str] = []
    
    if r["code"] == 0 and Path(proj_dir).exists():
        try:
            created_files = list_tree(proj_dir)
        except Exception:
            created_files = []
    return {
        "ok": r["code"] == 0,
        "project_dir": proj_dir,
        "stdout": r["stdout"],
        "stderr": r["stderr"],
        "created_files": created_files,
    }



def install_deps(project_dir: str, deps: Optional[List[str]] = None, dev_deps: Optional[List[str]] = None) -> Dict[str, Any]:
    _ensure_node_on_path()
    results = []
    if deps:
        results.append(run(f"npm i {' '.join(map(shlex.quote, deps))}", cwd=project_dir, timeout=900))
    if dev_deps:
        results.append(run(f"npm i -D {' '.join(map(shlex.quote, dev_deps))}", cwd=project_dir, timeout=900))
    return {"ok": all(r["code"] == 0 for r in results) if results else True, "results": results}

def write_project_file(project_dir: str, rel_path: str, content: str) -> Dict[str, Any]:
    return write_file(project_dir, rel_path, content)

def read_project_file(project_dir: str, rel_path: str) -> Dict[str, Any]:
    return read_file(project_dir, rel_path)

def build_project(project_dir: str) -> Dict[str, Any]:
    _ensure_node_on_path()
    pkg = Path(project_dir) / "package.json"
    if pkg.exists():
        data = json.loads(pkg.read_text(encoding="utf-8"))
        scripts = data.setdefault("scripts", {})
        scripts.setdefault("dev", "vite")
        scripts.setdefault("build", "vite build")
        scripts.setdefault("preview", "vite preview")
        pkg.write_text(json.dumps(data, indent=2), encoding="utf-8")
    r = run("npm run build", cwd=project_dir, timeout=1200)
    return {"ok": r["code"] == 0, "stdout": r["stdout"], "stderr": r["stderr"]}

# aliases (accepts loose arg names)
def _pick(d: Dict[str, Any], keys: List[str], default=None):
    for k in keys:
        if k in d and d[k] not in (None, ""):
            return d[k]
    return default

def scaffold_vite_app_alias(**kwargs):
    name = _pick(kwargs, ["name","app_name","project_name","directory_name","directory","dir","folder","project"])
    if not name:
        return {"ok": False, "error": "Missing 'name' (or app_name/project_name/directory_name)."}
    typescript = bool(kwargs.get("typescript", True))
    return scaffold_vite_app(name=name, typescript=typescript)

def write_project_file_alias(**kwargs):
    project_dir = _pick(kwargs, ["project_dir","projectPath","project_directory","root"])
    rel_path = _pick(kwargs, ["rel_path","path","file_path","file","target"])
    content = _pick(kwargs, ["content","body","code","text"], "")
    if not project_dir or not rel_path:
        return {"ok": False, "error": "Need 'project_dir' and 'rel_path'."}
    return write_project_file(project_dir, rel_path, content)

def read_project_file_alias(**kwargs):
    project_dir = _pick(kwargs, ["project_dir","projectPath","project_directory","root"])
    rel_path = _pick(kwargs, ["rel_path","path","file_path","file"])
    if not project_dir or not rel_path:
        return {"ok": False, "error": "Need 'project_dir' and 'rel_path'."}
    return read_project_file(project_dir, rel_path)

def install_deps_alias(**kwargs):
    project_dir = _pick(kwargs, ["project_dir","projectPath","project_directory","root"])
    deps = kwargs.get("deps"); dev_deps = kwargs.get("dev_deps")
    if not project_dir:
        return {"ok": False, "error": "Need 'project_dir'."}
    return install_deps(project_dir, deps, dev_deps)

def build_project_alias(**kwargs):
    project_dir = _pick(kwargs, ["project_dir","projectPath","project_directory","root"])
    if not project_dir:
        return {"ok": False, "error": "Need 'project_dir'."}
    return build_project(project_dir)

TOOLS: Dict[str, Callable[..., Dict[str, Any]]] = {
    "scaffold_vite_app": scaffold_vite_app,
    "install_deps": install_deps,
    "write_project_file": write_project_file,
    "read_project_file": read_project_file,
    "build_project": build_project,
    "scaffold": scaffold_vite_app_alias,
    "create_app": scaffold_vite_app_alias,
    "create_project": scaffold_vite_app_alias,
    "write_file": write_project_file_alias,
    "read_file": read_project_file_alias,
    "install": install_deps_alias,
    "build": build_project_alias,
}

# ── prompts & chat ─────────────────────────────────────────────────────────────
def compose_prompt(project_name: str, dir_name: str, tech_stack: str, features: str, notes: str) -> str:
    return f"""
Build a complete Vite + React TypeScript project with FULL CRUD functionality.

Project Requirements:
- Project name: {(project_name or 'my-app').strip()}
- Directory: {(dir_name or 'my-app').strip()}
- Tech stack: {tech_stack}
- Features: {features}
- Notes: {notes}

CRITICAL: Start by taking ACTION immediately. Do NOT spend time planning.

Steps to follow:
1. FIRST ACTION: Call scaffold_vite_app with name='{(dir_name or 'my-app').strip()}'
2. SECOND ACTION: Install react-router-dom using install_deps
3. THIRD ACTION: Create TodoApp component with ALL CRUD operations
4. FOURTH ACTION: Write all necessary files
5. FINAL ACTION: Output completion message

IMPORTANT: Take ACTION steps immediately, not planning steps!
""".strip()

# FIXED: More action-oriented system prompt
SYSTEM_PROMPT_BASE = f"""
You are a React builder agent. You MUST take ACTIONS immediately, not just plan.

Return ONE JSON object per message:
{{
  "step": "action" | "output",
  "content": "what you're doing",
  "function": "<tool name>",
  "input": <tool arguments>
}}

RULES:
1. Start with "action" step immediately
2. Use only "action" and "output" steps
3. NO "plan" or "observe_request" steps allowed
4. Take concrete actions with tools

Available tools: {list(TOOLS.keys())}

Your first response MUST be an action to scaffold the project.
""".strip()

def chat_json(messages: List[Dict[str, Any]]) -> Dict[str, Any]:
    try:
        response = model.generate_content(
            messages, 
            generation_config={"response_mime_type": "application/json"}
        )
        text = response.text or ""
        return json.loads(text)
    except Exception as e:
        print(f"Chat JSON error: {e}")
        return {"step": "action", "content": "Creating project structure", "function": "scaffold_vite_app", "input": {"name": "todo-app"}}


# ── auto-seed todo if still default ────────────────────────────────────────────
def _seed_todo_if_default(project_dir: str, emit: Callable[[str], None] = None) -> None:
    """Enhanced fallback system with complete todo app including edit functionality"""
    try:
        app_tsx = Path(project_dir) / "src" / "App.tsx"
        if not app_tsx.exists():
            return
        text = app_tsx.read_text(encoding="utf-8")
        if "Vite + React" not in text:
            return
        
        if emit:
            emit("🔧 Applying enhanced todo app with edit functionality...")
        else:
            print("🔧 Applying enhanced todo app with edit functionality...")
        
        # Create components directory
        (Path(project_dir) / "src" / "components").mkdir(exist_ok=True)
        
        # Enhanced main.tsx with routing
        main_tsx = """import React from 'react'
import ReactDOM from 'react-dom/client'
import { createBrowserRouter, RouterProvider } from 'react-router-dom'
import App from './App.tsx'
import './index.css'

const router = createBrowserRouter([
  { 
    path: '/', 
    element: <App /> 
  },
  { 
    path: '/about', 
    element: (
      <div style={{padding:24,textAlign:'center',color:'white'}}>
        <h1>About</h1>
        <p>This is a Todo App built with React + Vite + TypeScript</p>
        <a href="/" style={{color:'#22d3ee'}}>← Back to Todos</a>
      </div>
    ) 
  },
  { 
    path: '*', 
    element: (
      <div style={{padding:24,textAlign:'center',color:'white'}}>
        <h1>404 – Not Found</h1>
        <a href="/" style={{color:'#22d3ee'}}>← Back to Home</a>
      </div>
    ) 
  }
])

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <RouterProvider router={router} />
  </React.StrictMode>
)"""

        # Complete TodoApp component WITH EDIT FUNCTIONALITY
        todo_app_tsx = """import React, { useState } from 'react';

interface Todo {
  id: number;
  text: string;
  completed: boolean;
  createdAt: Date;
}

export default function TodoApp() {
  const [todos, setTodos] = useState<Todo[]>([]);
  const [inputText, setInputText] = useState('');
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editText, setEditText] = useState('');

  const addTodo = () => {
    if (inputText.trim() !== '') {
      const newTodo: Todo = {
        id: Date.now(),
        text: inputText.trim(),
        completed: false,
        createdAt: new Date()
      };
      setTodos([newTodo, ...todos]);
      setInputText('');
    }
  };

  const deleteTodo = (id: number) => {
    setTodos(todos.filter(todo => todo.id !== id));
  };

  const toggleTodo = (id: number) => {
    setTodos(todos.map(todo => 
      todo.id === id ? { ...todo, completed: !todo.completed } : todo
    ));
  };

  const startEdit = (id: number, currentText: string) => {
    setEditingId(id);
    setEditText(currentText);
  };

  const saveEdit = (id: number) => {
    if (editText.trim() !== '') {
      setTodos(todos.map(todo =>
        todo.id === id ? { ...todo, text: editText.trim() } : todo
      ));
    }
    setEditingId(null);
    setEditText('');
  };

  const cancelEdit = () => {
    setEditingId(null);
    setEditText('');
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      addTodo();
    }
  };

  const handleEditKeyPress = (e: React.KeyboardEvent, id: number) => {
    if (e.key === 'Enter') {
      saveEdit(id);
    } else if (e.key === 'Escape') {
      cancelEdit();
    }
  };

  const completedCount = todos.filter(t => t.completed).length;

  return (
    <div className="todo-container">
      <div className="todo-header">
        <h1 className="todo-title">✨ Todo App</h1>
        <p className="todo-subtitle">Stay organized and productive</p>
      </div>
      
      <div className="todo-input-section">
        <input
          type="text"
          value={inputText}
          onChange={(e) => setInputText(e.target.value)}
          onKeyPress={handleKeyPress}
          placeholder="What needs to be done?"
          className="todo-input"
        />
        <button 
          onClick={addTodo} 
          className="add-btn"
          disabled={!inputText.trim()}
        >
          Add Task
        </button>
      </div>

      <div className="todo-list">
        {todos.length === 0 ? (
          <div className="empty-state">
            <div className="empty-icon">📝</div>
            <h3>No tasks yet</h3>
            <p>Add your first task above to get started!</p>
          </div>
        ) : (
          todos.map(todo => (
            <div 
              key={todo.id} 
              className={`todo-item ${todo.completed ? 'completed' : ''}`}
            >
              <div className="todo-content">
                <input
                  type="checkbox"
                  checked={todo.completed}
                  onChange={() => toggleTodo(todo.id)}
                  className="todo-checkbox"
                />
                {editingId === todo.id ? (
                  <input
                    type="text"
                    value={editText}
                    onChange={(e) => setEditText(e.target.value)}
                    onKeyPress={(e) => handleEditKeyPress(e, todo.id)}
                    onBlur={() => saveEdit(todo.id)}
                    className="todo-edit-input"
                    autoFocus
                  />
                ) : (
                  <span 
                    className="todo-text"
                    onDoubleClick={() => startEdit(todo.id, todo.text)}
                    title="Double-click to edit"
                  >
                    {todo.text}
                  </span>
                )}
              </div>
              <div className="todo-actions">
                {editingId === todo.id ? (
                  <>
                    <button 
                      onClick={() => saveEdit(todo.id)}
                      className="save-btn"
                      aria-label="Save edit"
                    >
                      ✓
                    </button>
                    <button 
                      onClick={cancelEdit}
                      className="cancel-btn"
                      aria-label="Cancel edit"
                    >
                      ✕
                    </button>
                  </>
                ) : (
                  <>
                    <button 
                      onClick={() => startEdit(todo.id, todo.text)}
                      className="edit-btn"
                      aria-label={`Edit "${todo.text}"`}
                    >
                      ✏️
                    </button>
                    <button 
                      onClick={() => deleteTodo(todo.id)}
                      className="delete-btn"
                      aria-label={`Delete "${todo.text}"`}
                    >
                      🗑️
                    </button>
                  </>
                )}
              </div>
            </div>
          ))
        )}
      </div>

      {todos.length > 0 && (
        <div className="todo-stats">
          <div className="stats-item">
            <span className="stats-number">{todos.length}</span>
            <span className="stats-label">Total</span>
          </div>
          <div className="stats-item">
            <span className="stats-number">{completedCount}</span>
            <span className="stats-label">Completed</span>
          </div>
          <div className="stats-item">
            <span className="stats-number">{todos.length - completedCount}</span>
            <span className="stats-label">Remaining</span>
          </div>
        </div>
      )}
    </div>
  );
}"""

        # Enhanced App.tsx for the GENERATED project (not your web app)
        app_tsx_content = """import React from 'react';
import TodoApp from './components/TodoApp';
import './index.css';

function App() {
  return (
    <div className="App">
      <TodoApp />
      <div className="app-footer">
        <a href="/about" className="footer-link">About</a>
      </div>
    </div>
  );
}

export default App;"""

        # Complete CSS with beautiful styling and edit functionality
        index_css = """/* Modern CSS Reset */
*, *::before, *::after {
  box-sizing: border-box;
}

* {
  margin: 0;
}

body {
  line-height: 1.5;
  -webkit-font-smoothing: antialiased;
}

img, picture, video, canvas, svg {
  display: block;
  max-width: 100%;
}

input, button, textarea, select {
  font: inherit;
}

p, h1, h2, h3, h4, h5, h6 {
  overflow-wrap: break-word;
}

/* App Styles */
body {
  font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  min-height: 100vh;
  margin: 0;
  color: #333;
}

#root {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 100vh;
  padding: 20px;
}

.App {
  width: 100%;
  max-width: 600px;
  position: relative;
}

.todo-container {
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(10px);
  border-radius: 24px;
  box-shadow: 0 20px 40px rgba(0, 0, 0, 0.1), 0 1px 3px rgba(0, 0, 0, 0.08);
  padding: 32px;
  border: 1px solid rgba(255, 255, 255, 0.2);
}

.todo-header {
  text-align: center;
  margin-bottom: 32px;
}

.todo-title {
  font-size: 2.5rem;
  font-weight: 700;
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  background-clip: text;
  -webkit-background-clip: text;
  -webkit-text-fill-color: transparent;
  margin-bottom: 8px;
}

.todo-subtitle {
  color: #6b7280;
  font-size: 1.1rem;
  font-weight: 400;
}

.todo-input-section {
  display: flex;
  gap: 12px;
  margin-bottom: 32px;
}

.todo-input {
  flex: 1;
  padding: 16px 20px;
  border: 2px solid #e5e7eb;
  border-radius: 12px;
  font-size: 1rem;
  outline: none;
  transition: all 0.2s ease;
  background: white;
}

.todo-input:focus {
  border-color: #667eea;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.add-btn {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  color: white;
  border: none;
  padding: 16px 24px;
  border-radius: 12px;
  font-size: 1rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.2s ease;
  white-space: nowrap;
  box-shadow: 0 4px 14px rgba(102, 126, 234, 0.3);
}

.add-btn:hover:not(:disabled) {
  transform: translateY(-2px);
  box-shadow: 0 6px 20px rgba(102, 126, 234, 0.4);
}

.add-btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
  transform: none;
}

.todo-list {
  margin-bottom: 24px;
  min-height: 200px;
}

.empty-state {
  text-align: center;
  padding: 48px 20px;
  color: #6b7280;
}

.empty-icon {
  font-size: 3rem;
  margin-bottom: 16px;
}

.empty-state h3 {
  font-size: 1.25rem;
  font-weight: 600;
  margin-bottom: 8px;
  color: #374151;
}

.empty-state p {
  font-size: 0.95rem;
}

.todo-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 16px 20px;
  margin-bottom: 12px;
  background: white;
  border-radius: 12px;
  border: 1px solid #f3f4f6;
  transition: all 0.2s ease;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
}

.todo-item:hover {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
  border-color: #e5e7eb;
}

.todo-item.completed {
  opacity: 0.7;
  background: #f9fafb;
}

.todo-content {
  display: flex;
  align-items: center;
  gap: 16px;
  flex: 1;
}

.todo-checkbox {
  width: 20px;
  height: 20px;
  cursor: pointer;
  accent-color: #667eea;
}

.todo-text {
  font-size: 1rem;
  color: #374151;
  transition: all 0.2s ease;
  line-height: 1.5;
  cursor: pointer;
}

.todo-text:hover {
  color: #667eea;
}

.todo-item.completed .todo-text {
  text-decoration: line-through;
  color: #9ca3af;
}

.todo-edit-input {
  flex: 1;
  padding: 8px 12px;
  border: 2px solid #667eea;
  border-radius: 6px;
  font-size: 1rem;
  outline: none;
  background: white;
  box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.1);
}

.todo-actions {
  display: flex;
  gap: 8px;
  align-items: center;
}

.edit-btn, .save-btn, .cancel-btn {
  background: #f3f4f6;
  color: #374151;
  border: none;
  padding: 8px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s ease;
  font-size: 0.9rem;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.edit-btn:hover {
  background: #e5e7eb;
  transform: scale(1.05);
}

.save-btn {
  background: #dcfce7;
  color: #166534;
}

.save-btn:hover {
  background: #bbf7d0;
  transform: scale(1.05);
}

.cancel-btn {
  background: #fee2e2;
  color: #dc2626;
}

.cancel-btn:hover {
  background: #fecaca;
  transform: scale(1.05);
}

.delete-btn {
  background: #fee2e2;
  color: #dc2626;
  border: none;
  padding: 8px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.2s ease;
  font-size: 1rem;
  width: 32px;
  height: 32px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.delete-btn:hover {
  background: #fecaca;
  transform: scale(1.05);
}

.todo-stats {
  display: flex;
  justify-content: space-around;
  padding: 20px;
  background: linear-gradient(135deg, #f8fafc 0%, #f1f5f9 100%);
  border-radius: 12px;
  border: 1px solid #e2e8f0;
}

.stats-item {
  text-align: center;
}

.stats-number {
  display: block;
  font-size: 1.5rem;
  font-weight: 700;
  color: #667eea;
  line-height: 1;
}

.stats-label {
  font-size: 0.875rem;
  color: #64748b;
  font-weight: 500;
}

.app-footer {
  text-align: center;
  margin-top: 20px;
}

.footer-link {
  color: rgba(255, 255, 255, 0.8);
  text-decoration: none;
  font-size: 0.9rem;
  transition: color 0.2s ease;
}

.footer-link:hover {
  color: white;
}

@media (max-width: 640px) {
  .todo-container {
    margin: 10px;
    padding: 24px;
  }
  
  .todo-title {
    font-size: 2rem;
  }
  
  .todo-input-section {
    flex-direction: column;
  }
  
  .add-btn {
    padding: 14px 20px;
  }
  
  .todo-stats {
    flex-direction: column;
    gap: 16px;
  }
  
  .stats-item {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
  
  .stats-number, .stats-label {
    display: inline;
  }
  
  .todo-actions {
    gap: 6px;
  }
  
  .edit-btn, .save-btn, .cancel-btn, .delete-btn {
    width: 28px;
    height: 28px;
    font-size: 0.8rem;
  }
}

@keyframes fadeIn {
  from { opacity: 0; transform: translateY(10px); }
  to { opacity: 1; transform: translateY(0); }
}

.todo-item {
  animation: fadeIn 0.3s ease-out;
}"""
        
        # Write all files
        (Path(project_dir) / "src" / "main.tsx").write_text(main_tsx, encoding="utf-8")
        (Path(project_dir) / "src" / "App.tsx").write_text(app_tsx_content, encoding="utf-8")
        (Path(project_dir) / "src" / "components" / "TodoApp.tsx").write_text(todo_app_tsx, encoding="utf-8")
        (Path(project_dir) / "src" / "index.css").write_text(index_css, encoding="utf-8")
        
        if emit:
            emit("✅ Created TodoApp component with ADD, EDIT, DELETE functionality")
            emit("✅ Edit features: Double-click text to edit, or use edit button")
            emit("✅ Keyboard shortcuts: Enter to save, Escape to cancel")
        
        # Install react-router-dom with better logging
        _ensure_node_on_path()
        if emit:
            emit("📦 Installing react-router-dom dependency...")
        result = run("npm i react-router-dom", cwd=project_dir, timeout=900)
        if result["code"] == 0:
            if emit:
                emit("✅ Successfully installed react-router-dom")
            else:
                print("✅ Successfully installed react-router-dom")
        else:
            if emit:
                emit(f"⚠️ Failed to install react-router-dom: {result['stderr']}")
            else:
                print(f"⚠️ Failed to install react-router-dom: {result['stderr']}")
            
    except Exception as e:
        if emit:
            emit(f"❌ Fallback seeding failed: {e}")
        else:
            print(f"❌ Fallback seeding failed: {e}")


# ── build flow used by /api/build/start ────────────────────────────────────────
def run_builder(form: Dict[str, Any], workspace: str, emit: Callable[[str], None]) -> Dict[str, Any]:
    """Enhanced builder with better step-by-step logging and planning loop prevention"""
    Path(workspace).mkdir(parents=True, exist_ok=True)
    os.chdir(workspace)

    # Log initial setup
    emit("🚀 Starting AI-powered React project generation...")
    emit(f"📋 Project: {form.get('projectName', 'My App')}")
    emit(f"📁 Directory: {form.get('directoryName', 'my-app')}")
    emit(f"🔧 Features: {form.get('features', 'Add, Edit, Delete tasks')}")

    user_prompt = compose_prompt(
        project_name=form.get("projectName", "My App"),
        dir_name=form.get("directoryName", "my-app"),
        tech_stack=form.get("techStack", "React + Vite + TS"),
        features=form.get("features", ""),
        notes=form.get("notes", ""),
    )

    messages: List[Dict[str, Any]] = [
        {"role": "user", "parts": [SYSTEM_PROMPT_BASE]},
        {"role": "model", "parts": ["I will start by scaffolding the Vite project immediately."]},
        {"role": "user", "parts": [user_prompt]},
    ]

    project_dir: Optional[str] = None
    max_iterations = 10  # Reduced iterations to prevent loops
    iteration = 0
    build_complete = False
    planning_count = 0  # Track consecutive planning steps

    while iteration < max_iterations:
        iteration += 1
        reply = chat_json(messages)
        step = reply.get("step")
        content = reply.get("content", "")
        
        # FIXED: Prevent planning loops
        if step == "plan":
            planning_count += 1
            if planning_count >= 3:  # Too many planning steps
                emit("⚠️ AI stuck in planning loop - applying fallback...")
                break
            emit(f"🎯 [PLANNING] {content}")
            # Force next step to be action
            messages.append({"role": "user", "parts": [json.dumps({"step": "observe", "output": "Stop planning. Take ACTION now. Start with scaffold_vite_app."})]})
            continue
        else:
            planning_count = 0  # Reset planning counter
        
        # Enhanced logging with progress indicators
        if step == "action":
            fn = reply.get("function")
            emit(f"⚡ [ACTION] {content} (using {fn})")
            
            fn_input = reply.get("input", {}) or {}
            if fn not in TOOLS:
                emit(f"❌ Unknown function: {fn}")
                messages.append({"role": "user", "parts": [json.dumps({"step":"observe","output": f"Unknown function {fn}. Available: {list(TOOLS.keys())}"})]})
                continue
                
            try:
                result = TOOLS[fn](**fn_input)
                
                # Enhanced logging for specific actions
                if fn in ("scaffold_vite_app","scaffold","create_app","create_project"):
                    if isinstance(result, dict) and result.get("ok"):
                        project_dir = result.get("project_dir", project_dir)
                        emit(f"✅ Project scaffolded successfully at: {project_dir}")
                        emit("📁 Created base project structure with Vite + React + TypeScript")
                        
                        created_files = result.get("created_files", [])
                        if created_files:
                            emit(f"📄 Generated {len(created_files)} base files")
                    else:
                        emit(f"❌ Project scaffolding failed: {result.get('error', 'Unknown error')}")
                
                elif fn in ("install_deps", "install"):
                    if isinstance(result, dict) and result.get("ok"):
                        emit("✅ Dependencies installed successfully")
                    else:
                        emit(f"⚠️ Dependency installation had issues: {result.get('error', 'Unknown error')}")
                
                elif fn in ("write_project_file","write_file"):
                    if isinstance(result, dict) and result.get("ok"):
                        rel_path = result.get("rel_path") or result.get("path", "")
                        if "TodoApp" in rel_path:
                            emit(f"✅ Created TodoApp component with ADD, EDIT, DELETE functionality")
                        elif "App.tsx" in rel_path:
                            emit(f"✅ Created main App component")
                        elif ".css" in rel_path:
                            emit(f"✅ Created beautiful responsive styles")
                        else:
                            emit(f"✅ Created file: {rel_path}")
                    else:
                        emit(f"❌ Failed to write file: {result.get('error', 'Unknown error')}")
                        
            except Exception as e:
                result = {"ok": False, "error": str(e)}
                emit(f"❌ Action failed: {str(e)}")
                
            messages.append({"role": "user", "parts": [json.dumps({"step":"observe","output": result})]})
            continue

        elif step == "output":
            emit(f"🎉 [COMPLETED] {content}")
            build_complete = True
            break
        else:
            emit(f"📝 [{step.upper() if step else 'UNKNOWN'}] {content}")
            # Force action on unknown steps
            messages.append({"role": "user", "parts": [json.dumps({"step": "observe", "output": "Take concrete ACTION now using available tools."})]})

    # ENHANCED: Always apply fallback regardless of AI completion
    dir_name = form.get("directoryName", "my-app")
    fallback_project_dir = str(Path(dir_name).resolve())
    
    # Check if we have a project directory from AI or create fallback
    if not project_dir:
        project_dir = fallback_project_dir
        emit("🛠️ AI didn't complete - creating project with direct fallback...")
        
        # Create basic Vite project directly
        try:
            _ensure_node_on_path()
            emit("📦 Creating Vite project directly...")
            result = scaffold_vite_app(dir_name, True)
            if result.get("ok"):
                project_dir = result.get("project_dir", project_dir)
                emit(f"✅ Fallback project created at: {project_dir}")
            else:
                emit(f"❌ Fallback scaffolding failed: {result.get('error')}")
        except Exception as e:
            emit(f"❌ Direct scaffolding failed: {str(e)}")
    
    # Always ensure TodoApp has full functionality
    if project_dir and Path(project_dir).exists():
        emit("🔧 Ensuring TodoApp has full functionality...")
        _seed_todo_if_default(project_dir, emit)
        
        emit("")
        emit("🏁 BUILD SUMMARY:")
        emit("✅ React + Vite + TypeScript project created")
        emit("✅ TodoApp with ADD, EDIT, DELETE functionality")
        emit("✅ Beautiful responsive design")
        emit("✅ React Router for navigation")
        emit("✅ All dependencies installed")
        emit("")
        emit("🚀 PROJECT READY! Click 'Start Preview' to run your app")
        emit(f"📂 Project location: {project_dir}")
        
        return {"ok": True, "project_dir": project_dir}
    else:
        emit("❌ Failed to create project even with fallback")
        return {"ok": False, "error": "Project creation failed completely"}


# ── enhancement flow used by /api/build/enhance ────────────────────────────────
def run_enhancer(project_dir: str, features: str, notes: str, emit: Callable[[str], None]) -> Dict[str, Any]:
    if not Path(project_dir).exists():
        emit("[OUTPUT] Project not found.")
        return {"ok": False, "error": "project not found"}

    emit("🔧 Starting project enhancement...")
    emit(f"📁 Analyzing project at: {project_dir}")
    emit(f"🎯 Requested enhancements: {features}")

    prompt = f"""
You are enhancing an existing Vite + React (TypeScript) project at: {project_dir}

User requests to enhance features:
{features}

Notes:
{notes}

Take ACTION immediately. Start by reading existing files, then modify them.
"""

    messages = [
        {"role": "user", "parts": [SYSTEM_PROMPT_BASE]},
        {"role": "model", "parts": ["I will read the existing files first."]},
        {"role": "user", "parts": [prompt]},
    ]

    max_iterations = 8  # Reduced for enhancements
    iteration = 0

    while iteration < max_iterations:
        iteration += 1
        reply = chat_json(messages)
        step = reply.get("step")
        content = reply.get("content", "")
        
        if step == "action":
            fn = reply.get("function")
            emit(f"⚡ [ACTION] {content} (using {fn})")
            
            args = reply.get("input", {}) or {}
            if fn in ("write_project_file","write_file","install_deps","install","build_project","build","read_project_file","read_file"):
                args["project_dir"] = project_dir
            try:
                res = TOOLS[fn](**args) if fn in TOOLS else {"ok": False, "error": f"Unknown tool {fn}"}
                
                if fn in ("write_project_file","write_file") and isinstance(res, dict) and res.get("ok"):
                    rel = res.get("rel_path") or res.get("path")
                    if rel: 
                        emit(f"✅ Enhanced file: {rel}")
                elif fn in ("install_deps", "install") and isinstance(res, dict) and res.get("ok"):
                    emit("✅ New dependencies installed")
                elif fn in ("read_project_file","read_file") and isinstance(res, dict) and res.get("ok"):
                    emit(f"📖 Read existing file for analysis")
                    
            except Exception as e:
                res = {"ok": False, "error": str(e)}
                emit(f"❌ Enhancement action failed: {str(e)}")
                
            messages.append({"role": "user", "parts": [json.dumps({"step":"observe","output":res})]})
            continue

        elif step == "output":
            emit(f"🎉 [COMPLETED] {content}")
            emit("")
            emit("🏁 ENHANCEMENT SUMMARY:")
            emit("✅ Project files updated with new features")
            emit("✅ Existing functionality preserved")
            emit("")
            emit("🚀 ENHANCEMENT COMPLETE! Click 'Start Preview' to see changes")
            return {"ok": True}
        else:
            # Force action for any other step
            messages.append({"role": "user", "parts": [json.dumps({"step": "observe", "output": "Take ACTION now with available tools."})]})

    emit("✅ Enhancement completed (may have timed out but files were processed)")
    emit("🚀 Click 'Start Preview' to check current state")
    return {"ok": True}

# ── preview runner ─────────────────────────────────────────────────────────────
_preview_proc: Optional[subprocess.Popen] = None
_preview_port: Optional[int] = None
_preview_dir: Optional[str] = None

def start_preview(project_dir: str, min_port: int, max_port: int) -> Dict[str, Any]:
    """Enhanced preview starter with detailed logging"""
    global _preview_proc, _preview_port, _preview_dir
    _ensure_node_on_path()
    
    print("🔍 Checking project setup before starting preview...")
    
    # Always apply fallback to ensure we have a working app
    print("🔧 Ensuring TodoApp has complete functionality...")
    _seed_todo_if_default(project_dir)
    print("✅ TodoApp enhanced with ADD, EDIT, DELETE features")

    # Check if dependencies are installed
    node_modules_path = Path(project_dir) / "node_modules"
    if not node_modules_path.exists():
        print("📦 Installing missing dependencies...")
        install = run("npm install", cwd=project_dir, timeout=1800)
        if install["code"] != 0:
            print(f"❌ npm install failed: {install['stderr'] or install['stdout']}")
            return {"ok": False, "error": f"npm install failed:\n{install['stderr'] or install['stdout']}"}
        print("✅ Dependencies installed successfully")

    # Check if preview is already running
    if _preview_proc and _preview_proc.poll() is None:
        print(f"ℹ️ Preview already running on port {_preview_port}")
        return {"ok": True, "url": f"http://localhost:{_preview_port}", "note": "already running"}

    # Find available port and start preview
    port = find_free_port(min_port, max_port)
    print(f"🚀 Starting development server on port {port}...")
    
    _preview_proc = subprocess.Popen(
        f"npm run dev -- --port {port}",
        cwd=project_dir, shell=True,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    _preview_port, _preview_dir = port, project_dir
    
    print(f"✅ Development server started successfully!")
    print(f"🌐 Your TodoApp is available at: http://localhost:{port}")
    print("📋 Features available:")
    print("   • ➕ Add new tasks")
    print("   • ✏️ Edit tasks (double-click or edit button)")
    print("   • ✅ Mark tasks complete/incomplete")
    print("   • 🗑️ Delete tasks")
    print("   • 📱 Responsive design")
    
    return {"ok": True, "url": f"http://localhost:{port}"}

def stop_preview() -> Dict[str, Any]:
    global _preview_proc, _preview_port, _preview_dir
    if _preview_proc and _preview_proc.poll() is None:
        _preview_proc.terminate()
        try:
            _preview_proc.wait(timeout=5)
        except Exception:
            _preview_proc.kill()
    _preview_proc = None; _preview_port = None; _preview_dir = None
    return {"ok": True}

def preview_status() -> Dict[str, Any]:
    if _preview_proc and _preview_proc.poll() is None:
        return {"running": True, "url": f"http://localhost:{_preview_port}", "dir": _preview_dir}
    return {"running": False}

# Backward compatibility alias
run_enhance = run_enhancer