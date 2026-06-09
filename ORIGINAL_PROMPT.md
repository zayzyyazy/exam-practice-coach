# Original Project Prompt

Build a complete **local-first adaptive exam practice app**.

## Goal

Practice for real exams in the style of your own uploaded materials — not a generic tutor.

## Courses

1. Mathe  
2. Python  

## Upload types

- Übungsblätter  
- Lecture files  
- Mock exams / Klausuren  
- Solutions / Musterlösungen  
- Other reference material  

## Core flow

```
Course → Materials → Topics → Subtopics → Aufgaben → Attempts → Feedback → Mistakes → Progress
```

## Requirements (original spec)

- Local SQLite + file storage  
- Optional OpenAI (user API key in Settings)  
- PDF/DOCX/TXT extraction  
- German exam-style Aufgaben for Mathe  
- Python Klausur-style coding tasks  
- Adaptive difficulty (score-based)  
- Mistake tracking  
- Safe Python code runner  

## What was delivered (v1.0)

| Original | Final |
|----------|-------|
| Streamlit UI | **Tauri desktop + Vite SPA** |
| 8 sidebar pages | **5 guided pages** (Home, Practice, Study Map, Library, Settings) |
| `streamlit run app.py` | **`./start.sh`** or double-click launcher |
| Same backend concepts | FastAPI + SQLite + local uploads |

All core features from the prompt are implemented. Streamlit was replaced per your request with a native desktop wrapper.
