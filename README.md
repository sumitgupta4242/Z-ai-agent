# ⚡ Local AI Google Workspace Controller

Control Gmail, Calendar, Drive, Sheets, Docs, and Contacts via natural language — powered by a **local Ollama LLM**. No data sent to OpenAI or Anthropic.

---

## Project Structure

```
workspace_ai/
├── auth/
│   └── google_auth.py        # OAuth2 flow + token management
├── tools/
│   ├── gmail_tool.py
│   ├── calendar_tool.py
│   ├── drive_tool.py
│   ├── sheets_tool.py
│   ├── docs_tool.py
│   └── people_tool.py
├── ui/
│   └── app.py                # Streamlit frontend
├── credentials/              # Runtime only — gitignored
│   └── .gitkeep
├── ollama_agent.py           # LLM brain + tool dispatcher
├── tool_registry.py          # Maps 25 tool names → functions
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── docker-entrypoint.sh
├── .dockerignore
├── .gitignore
└── README.md
```

---

## Option A — Run Locally (without Docker)

### 1. Prerequisites
- Python 3.11+
- [Ollama](https://ollama.com) installed

### 2. Install dependencies
```bash
pip install -r requirements.txt
```

### 3. Start Ollama
```bash
ollama serve
ollama pull llama3
```

### 4. Run
```bash
streamlit run ui/app.py
```

### 5. Open browser
Go to **http://localhost:8501** and follow the 3-step setup:
1. Upload `client_secret.json`
2. Connect Google Account (OAuth browser popup)
3. Start chatting

---

## Option B — Run with Docker

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running
- Ollama running on your host machine (`ollama serve`)

### Step 1 — Create the credentials folder
```bash
mkdir -p credentials
```
> Put your `client_secret.json` here before or after building — the app lets you upload it via the UI too.

### Step 2 — Build the image
```bash
docker build -t workspace-ai .
```

### Step 3 — Run with docker-compose (recommended)
```bash
docker-compose up
```

Or run manually:
```bash
docker run -p 8501:8501 \
  -v $(pwd)/credentials:/app/credentials \
  -e OLLAMA_HOST=http://host.docker.internal:11434 \
  --add-host host.docker.internal:host-gateway \
  workspace-ai
```

### Step 4 — Open browser
Go to **http://localhost:8501**

### Step 5 — OAuth inside Docker (important)
When you click "Connect Google Account", a browser URL will be printed in the Docker logs. Copy-paste it into your host browser to complete the OAuth flow. The `token.json` will be saved to `./credentials/` and persist across container restarts.

```bash
# Watch logs for the OAuth URL:
docker-compose logs -f
```

---

## Google Cloud Setup (one-time)

1. Go to [Google Cloud Console](https://console.cloud.google.com)
2. Create a project (or use existing)
3. Enable these APIs:
   - Gmail API
   - Google Calendar API
   - Google Drive API
   - Google Sheets API
   - Google Docs API
   - People API
4. Go to **APIs & Services → Credentials → Create Credentials → OAuth 2.0 Client ID**
5. Application type: **Desktop App**
6. Download the JSON → this is your `client_secret.json`

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_HOST` | `http://localhost:11434` | Ollama API URL. Use `http://host.docker.internal:11434` inside Docker |
| `STREAMLIT_SERVER_PORT` | `8501` | Port for Streamlit |

---

## Security Notes

- `client_secret.json` and `token.json` are in `.gitignore` — they will **never** be committed
- Credentials are stored in `./credentials/` which is mounted as a Docker volume
- All AI inference runs locally via Ollama — no prompts leave your machine
- Your Google data is only accessed via your own OAuth credentials

---

## Example Prompts

```
Show me my next 5 meetings
Find unread emails from Rahul this week
Create a calendar event tomorrow at 3pm called Team Standup
Search Drive for last quarter's report and share it with priya@company.com
Create a Google Doc called "Q2 Summary" and write a brief intro
Append a new expense row to my Expenses spreadsheet: Lunch, 450, today
```