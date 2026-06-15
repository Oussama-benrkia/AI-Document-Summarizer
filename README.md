# AI Document Summarizer

Upload a PDF or TXT document and receive an instant AI-generated summary powered by **Google Gemini** and orchestrated by **LangChain**.

---

## Features

- **PDF & TXT support** — extract text from all PDF pages or plain-text files
- **LangChain map-reduce pipeline** — split long documents into chunks, summarize each chunk, then combine into a single coherent summary
- **Google Gemini integration** — powered by `gemini-2.5-flash` (configurable)
- **Clean, responsive UI** — drag-and-drop upload, loading spinner, error display
- **Download & copy** — save the summary as a `.txt` file or copy to clipboard
- **Fully in-memory** — no files written to disk during processing

---

## Architecture

```
User Browser
     │
     │  GET /         → index.html (Jinja2)
     │  POST /summarize (multipart)
     ▼
FastAPI (app/main.py)
     │
     ├─ routes/summarize.py   ← request validation & routing
     │
     ├─ services/document_service.py
     │     └─ extract_text()  ← pypdf (PDF) or decode (TXT)
     │
     ├─ services/summary_service.py
     │     ├─ RecursiveCharacterTextSplitter  (LangChain)
     │     ├─ MAP step   → prompts/summary_prompt.MAP_PROMPT
     │     │               → ChatGoogleGenerativeAI (per chunk)
     │     └─ REDUCE step → prompts/summary_prompt.COMBINE_PROMPT
     │                      → ChatGoogleGenerativeAI (final)
     │
     └─ services/gemini_service.py
           └─ get_llm() → ChatGoogleGenerativeAI singleton
```

---

## Tech Stack

| Layer      | Technology                                          |
|------------|-----------------------------------------------------|
| Backend    | Python 3.14 · FastAPI 0.115 · Uvicorn 0.34          |
| AI / LLM   | Google Gemini via `langchain-google-genai 2.1`      |
| LangChain  | `langchain 0.3` · `langchain-core 0.3` · `langchain-text-splitters 0.3` |
| PDF        | `pypdf 5.4`                                         |
| Templates  | Jinja2 3.1                                          |
| Frontend   | Vanilla HTML5 · CSS3 · JavaScript (ES6+)            |
| Config     | `python-dotenv`                                     |

---

## Installation

### Prerequisites

- Python 3.10+ (tested on 3.14.5)
- A Google Gemini API key — get one free at [aistudio.google.com/app/apikey](https://aistudio.google.com/app/apikey)

### 1 — Clone or download the project

```bash
cd /path/to/document-summarizer
```

### 2 — Create and activate a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate        # Linux / macOS
# venv\Scripts\activate         # Windows
```

### 3 — Install dependencies

```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 4 — Configure your API key

```bash
cp .env.example .env
# Open .env and set:  GOOGLE_API_KEY=<your-key>
```

### 5 — Start the server

```bash
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Open **http://localhost:8000** in your browser.

---

## Project Structure

```
document-summarizer/
├── app/
│   ├── main.py                    # FastAPI app, mounts static + templates
│   ├── routes/
│   │   └── summarize.py           # GET / and POST /summarize endpoints
│   ├── services/
│   │   ├── document_service.py    # PDF/TXT text extraction
│   │   ├── gemini_service.py      # ChatGoogleGenerativeAI singleton factory
│   │   └── summary_service.py     # LangChain map-reduce orchestration
│   ├── prompts/
│   │   └── summary_prompt.py      # MAP_PROMPT + COMBINE_PROMPT templates
│   ├── static/
│   │   ├── css/style.css          # Responsive UI styles
│   │   └── js/app.js              # Drag-drop, fetch, copy, download logic
│   └── templates/
│       └── index.html             # Jinja2 HTML template
├── uploads/                       # Placeholder directory (processing is in-memory)
├── .env                           # Your API key — never commit this
├── .env.example                   # Safe template to commit
├── requirements.txt               # Pinned dependencies
├── README.md
└── .gitignore
```

---

## API Reference

### `GET /`
Returns the HTML single-page interface.

### `POST /summarize`

Accepts `multipart/form-data` with a single field `file` (`.pdf` or `.txt`).

**Success `200`:**
```json
{
  "summary": "This document discusses...",
  "filename": "report.pdf",
  "char_count": 12543
}
```

**Error responses:**

| Status | Cause |
|--------|-------|
| `400`  | No file attached |
| `415`  | Unsupported file type |
| `422`  | Empty file or extraction failed |
| `503`  | `GOOGLE_API_KEY` not set |
| `500`  | Extraction or AI error |

---

## Environment Variables

| Variable       | Default            | Description                          |
|----------------|--------------------|--------------------------------------|
| `GOOGLE_API_KEY` | *(required)*     | Your Google Gemini API key           |
| `GEMINI_MODEL` | `gemini-2.5-flash` | Gemini model name                    |
| `CHUNK_SIZE`   | `4000`             | Characters per text chunk            |
| `CHUNK_OVERLAP`| `400`              | Overlap between adjacent chunks      |
| `APP_HOST`     | `0.0.0.0`          | Server bind address                  |
| `APP_PORT`     | `8000`             | Server port                          |

---

## User Workflow

```
1. Open  http://localhost:8000
2. Drag-drop or click to select a PDF or TXT file
3. Click "Summarize Document"
4. Wait for Gemini AI to process (spinner shown)
5. Read the generated summary
6. Click "Download .txt" or "Copy" to save the result
```

---

## Docker Deployment

### 1. Add your API key to `.env`

```
GOOGLE_API_KEY=your_key_here
```

### 2. Build and start

```bash
docker compose up --build
```

### 3. Open your browser

```
http://localhost:8000
```

### Run in background

```bash
docker compose up --build -d
```

### Stop

```bash
docker compose down
```

---

## Screenshots

### Upload Page
![Upload Page](screenshots/01_upload_page.png)

### Summary Results
![Summary Results](screenshots/02_summary_results.png)

---

## Future Improvements

- [ ] OCR support for scanned PDFs (via `pytesseract`)
- [ ] DOCX and Markdown file support
- [ ] Summary length selector (brief / standard / detailed)
- [ ] History panel showing past summaries (session storage)
- [ ] Dark mode UI
- [ ] Streaming response for real-time summary display
- [ ] Multi-file batch processing
