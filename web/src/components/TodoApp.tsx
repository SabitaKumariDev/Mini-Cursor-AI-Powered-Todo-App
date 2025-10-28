import React, { useState } from 'react';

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
}