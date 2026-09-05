# Home AI

A private, local-first home assistant coordinator. The Surface runs the API, database and scheduled jobs; every other device uses its browser or optional lightweight device agent. No cloud model is required: when Ollama is not configured, Home AI still provides the dashboard, unified local notification store, tasks, device presence, briefing and fact-only summaries.

## What is included now

- FastAPI + SQLite coordinator with API-key authentication and per-device hashed tokens
- React responsive dashboard for desktop, iPad and iPhone browsers
- Device registration + heartbeat protocol, with a conservative agent that never executes shell commands
- Unified notification, task, integration-settings, chat, daily briefing and data-deletion APIs
- Ollama-compatible provider abstraction and a reliable no-model fallback
- Scheduler-based notification retention cleanup, plus audit-ready safe-tool definitions
- Tests for authentication, device identity, notifications, tasks and briefing

Email, Slack and Discord are **configuration-ready but not connected yet**. That is intentional: OAuth application IDs, redirect URLs, bot installation and their encrypted credential storage must be created with your own accounts. Home AI will never ask for your mail password or scrape a service.

## First run on the Surface (Windows)

1. Install Python 3.12 or newer and Node.js 20 or newer. During Python installation, check **Add Python to PATH**.
2. Copy `.env.example` to `.env`. Set `HOME_AI_API_KEY` to a long random value. Do not share or commit it. Add your reserved Surface LAN address to `HOME_AI_ALLOWED_ORIGINS` (for example `http://192.168.1.50:5173`) so browser clients can call the API.
3. In PowerShell, from this project folder:

   ```powershell
   cd backend
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

   `0.0.0.0` makes the service available only through your local network interface; protect it with Windows Firewall and never port-forward it on your router. For first testing, use `--host 127.0.0.1`.

4. In a second terminal:

   ```powershell
   cd frontend
   npm install
   npm run dev -- --host 0.0.0.0
   ```

5. On the Surface, open `http://localhost:5173`. On your Mac/iPhone/iPad, open `http://SURFACE-LAN-IP:5173`. The dashboard automatically uses that same host on API port 8000. Enter the API key once; it stays only in that browser's local storage.

## Optional local AI

Install [Ollama](https://ollama.com/) on the Surface, select a model that fits its hardware, then set `HOME_AI_OLLAMA_MODEL` in `.env` (for example, the exact name returned by `ollama list`). Restart the API. Home AI detects availability at `/api/health`; it never sends your messages to a cloud AI provider.

## Optional local natural voice (Kokoro)

Home AI can replace the browser's basic voice with Kokoro, a free local ONNX speech model. It runs on the Surface CPU; the one-time model download is roughly 300 MB. No audio or text is sent to a voice API.

1. From the activated backend virtual environment, install the new dependencies and download the model files:

   ```powershell
   cd C:\Users\zheng\OneDrive\Desktop\RobbieHomeAI\backend
   .\.venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   python ..\scripts\setup_kokoro.py
   ```

2. Restart the backend and frontend. The chat card will show a **Local voice** picker when the model is ready. Start with `af_heart`, then try the other included American and British voices.

3. If the browser prevents automatic sound after a response, select **Read aloud** once; browsers sometimes require a direct tap before allowing audio playback.

## Add a device agent

1. Copy `agent/device_agent/config.example.json` to a private `config.json` on that device.
2. Set `server_url` to `http://SURFACE-LAN-IP:8000` and paste the same initial API key. Restrict `allowed_applications` and `workspace` before adding any future action handlers.
3. Create a Python environment, install `agent/requirements.txt`, then run `python -m device_agent.main /path/to/config.json` from `agent/`.
4. After the first registration, remove `api_key` from the agent config if you wish. Its generated token is stored beside the config and is used for heartbeats.

## Integrations: safe next steps

Create separate OAuth apps/bots under your own Email provider, Slack and Discord developer consoles. Use the smallest scopes: read-only and only selected folders/channels/servers. Store client credentials outside Git (in `.env` or an OS secrets manager). Gmail OAuth is implemented below; Slack and Discord remain configuration-only until their OAuth flows are added.

### Gmail (read-only) setup

Home AI's Gmail connector requests only `gmail.readonly`. It never sends, deletes, marks Gmail mail as read, or stores your Google password. Its encrypted local credential allows later manual syncs without re-entering your password.

1. In Google Cloud Console, create/select a personal project and enable **Gmail API**.
2. Configure the OAuth consent screen. While the app is in testing, add your own Gmail address as a test user.
3. Create an **OAuth client ID** of type **Web application**. Add this exact Authorized redirect URI:

   ```text
   http://localhost:8000/api/integrations/email/gmail/callback
   ```

4. On the Surface, add the Google client ID and client secret to the root `.env`. Generate a local encryption key inside the activated backend environment and copy its output into `.env`:

   ```powershell
   python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
   ```

   ```text
   HOME_AI_GMAIL_CLIENT_ID=...
   HOME_AI_GMAIL_CLIENT_SECRET=...
   HOME_AI_GMAIL_REDIRECT_URI=http://localhost:8000/api/integrations/email/gmail/callback
   HOME_AI_ENCRYPTION_KEY=...
   ```

5. Install the newly added dependency and restart the backend:

   ```powershell
   python -m pip install -r requirements.txt
   python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
   ```

6. On the **Surface itself**, open `http://localhost:5173`, choose **Connect Gmail**, complete Google's consent screen, then return to the dashboard and select **Sync Gmail**. The callback uses `localhost`, so do this on the Surface—not a Mac/iPhone/iPad browser.

## Validation

```bash
cd backend
pytest
```

## API and safety notes

- All `/api/*` data endpoints require `X-API-Key`; `/api/health` intentionally does not reveal private data.
- Device heartbeats require a unique `X-Device-Token`, stored hashed in SQLite.
- `DELETE /api/data` deletes all Home AI records locally. It does not revoke external OAuth access; revoke that through the provider too.
- No endpoint can run a shell command. Future actions must go through a typed, authorized, audited command queue with a user approval state.
- Before daily use, reserve the Surface's LAN IP in your router and configure its firewall to accept port 8000/5173 only from the private network.
