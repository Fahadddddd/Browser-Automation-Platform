# Browser Automation Platform

A fullstack browser automation platform built with FastAPI, Next.js, PostgreSQL, WebSockets, and Playwright.

The system allows users to:

- submit automation jobs
- stream live execution logs
- capture screenshots
- extract browser data
- retry failed jobs
- monitor execution states in realtime

---

# Tech Stack

## Frontend

- Next.js 16
- TypeScript
- TailwindCSS

## Backend

- FastAPI
- SQLAlchemy
- PostgreSQL
- WebSockets
- Playwright

---

# Features

- Live websocket event streaming
- Browser automation with Playwright
- Screenshot capture
- Persistent job storage
- Retry failed jobs
- Realtime execution logs
- Dockerized PostgreSQL
- Clean UI with execution lifecycle tracking

---

# Project Structure

```text
project-root/
│
├── backend/
│   ├── app/
│   ├── screenshots/
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── app/
│   ├── components/
│   └── lib/
│
├── docker-compose.yml
├── README.md
└── reasoning.md
```

---

# Local Setup

## 1. Clone Repository

```bash
git clone <repo_url>
```

---

## 2. Start PostgreSQL

From project root:

```bash
docker compose up -d
```

---

## 3. Backend Setup

```bash
cd backend
```

Create virtual environment:

```bash
py -3.12 -m venv venv
```

Activate:

### Windows

```bash
venv\Scripts\activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

Install Playwright Chromium:

```bash
python -m playwright install chromium
```

Run backend:

```bash
uvicorn app.main:app --loop asyncio
```

Backend runs at:

```text
http://127.0.0.1:8000
```

---

## 4. Frontend Setup

```bash
cd frontend
```

Install dependencies:

```bash
npm install
```

Run frontend:

```bash
npm run dev
```

Frontend runs at:

```text
http://localhost:3000
```

---

# Example Job

```json
{
  "url": "https://quotes.toscrape.com",
  "goal": "Extract page title"
}
```

---

# Realtime Events

The system streams live websocket events:

- browser.launching
- browser.launched
- page.navigating
- page.loaded
- data.extracted
- screenshot.captured
- job.completed
- job.failed

---

# Screenshots

Screenshots are stored locally:

```text
backend/screenshots/
```

and exposed through FastAPI static file serving.

---

# Failure Handling

The system handles:

- invalid URLs
- page navigation failures
- browser launch failures
- retry workflows

Errors are normalized for cleaner UI presentation.

---

# Future Improvements

- Queue workers (Celery / Redis)
- Multi-step automation workflows
- Authentication
- Browser session persistence
- Parallel execution
- Cloud screenshot storage
- AI-driven automation agents

---

# Author

Built By Fahad as a take-home assignment project.