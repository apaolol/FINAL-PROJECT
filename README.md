# Timpla CDO

Timpla CDO is a DS314 Generative AI chatbot for **SDG 8 — Decent Work and Economic Growth**. It helps aspiring food and beverage entrepreneurs in Cagayan de Oro gather local evidence and plan a small pilot before committing money.

## Run the local demo

Use Python 3.12. If you already have the class workspace, open its `FINAL PROJECT` folder in PowerShell. For a new copy, clone the repository with Git and enter the clone:

```powershell
git clone https://github.com/apaolol/FINAL-PROJECT.git
cd FINAL-PROJECT
```

From the folder containing `main.py` and `requirements.txt`, run:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pip check
$env:GEMINI_API_KEY = " "
$env:OLLAMA_MODEL = " "
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

If the Windows Python launcher is unavailable, use `python -m venv .venv` after confirming `python --version` reports Python 3.12. On macOS or Linux, use `python3.12 -m venv .venv` and `.venv/bin/python` for installation, startup, and tests. Run the Uvicorn command with `GEMINI_API_KEY= OLLAMA_MODEL=` before the Python executable for the guided demo.

Open [Timpla CDO](http://127.0.0.1:8000/) while the server is running. The [health endpoint](http://127.0.0.1:8000/health) returns `{"status":"ok"}`. If port 8000 is busy, choose another port in the command and browser URL. Install dependencies with internet access. Guided chat uses bundled data and needs no credentials or model server. Citation links open the original online sources.

### Optional model-assisted chat

Create a private `.env` beside `main.py` to configure a provider. Set `GEMINI_API_KEY` for Gemini and optionally `GEMINI_MODEL` to override `gemini-3.1-flash-lite`. For local Ollama, start Ollama, run `ollama pull qwen2.5-coder:7b`, and set `OLLAMA_MODEL=qwen2.5-coder:7b`. Start Uvicorn from a fresh terminal so the guided demo's blank environment values do not override `.env`. When configured, Gemini runs first, then configured Ollama on failure, then guided mode if no provider succeeds. With only Ollama configured, it starts there. Keep `.env` and keys private.

## Demo and tests

Use **Model for next message** to choose Gemini, Ollama, or Automatic while keeping the same conversation and saved plan. Configure both providers before starting the server to make both choices available. The status below the selector shows the mode used for the most recent reply. `python main.py` starts directly without an interactive model prompt.

In a second terminal at the repository root, run:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Try these prompts in the browser. Start a new conversation before step 5, then send steps 5 and 6 in the same session.

1. Which public market is in Lapasan?
2. Scan competitors for shawarma rice in Lapasan.
3. Compare the 2024 population of Carmen and Balulang.
4. Estimate break-even. Selling price PHP 160, unit cost PHP 95, fixed costs PHP 2,500 per event.
5. Scan competitors for matcha burgers in CDO. My budget is PHP 3,000.
6. Switch to Nazareth. My budget is PHP 2,500 instead.

The test suite covers the chat guardrail, provider fallback, and the demo scenarios above.

## Data and limitations

The [data notes](knowledge/README.md) describe the cited corpus, exact indicator tables, and [menu CSV](knowledge/cdo_menu_observations.csv) loaded at startup. Menu observations cover selected listings. Availability, customer demand, and profitability require separate evidence. Break-even covers the costs entered. Guided mode handles the suggested prompts and common English follow-ups. Conversation memory expires after an hour idle and resets on restart or when the user starts a new chat.

## DS314 submission

Submit the [GitHub repository](https://github.com/apaolol/FINAL-PROJECT) and provide the documentation report separately. The instructor waived Render deployment and the public app URL. Use the local demo for app evidence.
- [Task index](TASKS.md) and [submission checklist](tasks/10-deployment-and-submission.md)
