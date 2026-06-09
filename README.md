# Exam Practice Coach

Local-first adaptive exam practice for **Mathe** and **Python**, built from your own Unterlagen.

## Quick start (Desktop)

Double-click **`Launch Exam Practice Coach.command`** on your Desktop.

Or from Terminal:

```bash
cd "$HOME/Desktop/Exam Practice Coach"
./start.sh
```

## What it does

- Upload Übungsblätter, lectures, Klausuren, solutions (PDF, DOCX, TXT, MD)
- Study map with topics and subtopics per course
- Generate and grade exam-style Aufgaben
- Track mistakes and progress
- Optional OpenAI key in Settings for smarter generation/feedback

## Stack

| Layer | Tech |
|-------|------|
| Desktop | Tauri 2 |
| UI | Vite + vanilla JS |
| API | Python FastAPI |
| Data | SQLite + local files |

No Streamlit. No Docker. No auth. No cloud DB.

## Pages

1. **Home** — dashboard, stats, quick actions
2. **Practice** — Aufgaben, mock exam, mistakes
3. **Study Map** — topic tree
4. **Library** — upload & manage materials
5. **Settings** — OpenAI API key, model, LLM toggle

## First-time setup

`start.sh` automatically:

1. Creates `.venv` and installs Python deps
2. Installs npm deps
3. Launches the desktop app (API on `:8765`, UI in Tauri window)

## Optional: OpenAI

Settings → paste API key → Save → Test Key.  
Default model: `gpt-4o-mini`. Works offline without a key (template-based tasks).

## Build release .app

```bash
npm run build
npm run tauri:build
```

Output: `src-tauri/target/release/bundle/macos/Exam Practice Coach.app`

The `.app` still needs the project folder (`.venv` + Python backend) beside it or run via `start.sh`.

## Data location

- Database: `data/app.db`
- Uploads: `data/uploads/`

## Limitations

- LLM topic extraction from PDFs requires API key
- Production `.app` is not fully self-contained (Python venv required)
- Code runner has basic safety only (3s timeout, blocked imports)

## Author

**zayzyyazy** — https://github.com/zayzyyazy
