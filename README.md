#  PreFlightAI

**Remembers every failed deploy, so you don't repeat it.**

PreFlightAI is a DevOps pipeline agent that checks a change *before* you ship it. It uses [Hindsight](https://github.com/vectorize-io/hindsight) agent memory to recall past deployment failures, flag risky changes and suggest fixes that have actually worked for your team before.

Most deploy failures aren't new. The same lock-heavy migration, the same connection-pool exhaustion, the same missing environment variable come back months later, after the people who fixed them have moved on. PreFlightAI keeps that history and uses it on every check.

---

## Features

| Tab | What it does |
|---|---|
| **Risk Check** | Describe a planned change and get a Low / Medium / High risk score, reasons, and a suggested fix, based on recalled past incidents |
| **OFF vs ON Compare** | Run the same change with memory off and on, side by side, to see what memory adds |
| **File Review** | Upload a `.sql`, `.yaml`, `.tf`, `.py`, `.sh`, `.diff` or similar file and check it against past incidents |
| **Record Outcome** | Save the result of a deploy (success or failure, plus notes) to memory so future checks learn from it |
| **Dashboard & Lessons** | Deployment stats by service, a filterable history, and a Hindsight `reflect` summary of recurring failure patterns |

---

## How Hindsight memory is used

Memory is the core of PreFlightAI, not an add-on. All three Hindsight operations are used:

| Operation | Where | Purpose |
|---|---|---|
| `retain` | `seed.py`, `record_outcome()` | Store each deployment: change, outcome, error log, root cause, fix |
| `recall` | `check_risk()` | Find the 8 most relevant past deploys for a planned change and give them to the LLM as evidence |
| `reflect` | `lessons()` | Reason across all stored deploys to find recurring failure causes and prevention steps |

```mermaid
flowchart LR
    U[Engineer] -->|planned change / file| A[PreFlightAI agent]
    A -->|recall| H[(Hindsight memory bank<br/>preflight-deploys-v2)]
    H -->|similar past incidents| A
    A -->|change + incidents| L[Groq LLM<br/>gpt-oss-120b]
    L -->|risk, reasons, fix| U
    U -->|deploy outcome| R[Record Outcome]
    R -->|retain| H
    H -->|reflect| S[Lessons learned]
```

👉 **Full explanation, with code and a before/after example: [HINDSIGHT.md](HINDSIGHT.md)**

---

## Tech stack

- **Memory:** [Hindsight](https://hindsight.vectorize.io/) by Vectorize (`hindsight-client`)
- **LLM:** [Groq](https://groq.com/), model `openai/gpt-oss-120b`, JSON response mode
- **UI:** Streamlit, with a custom dark theme (`.streamlit/config.toml`)
- **Data:** pandas, with a sample dataset in `data/deploys.json`

---

## Project structure

```
PreFlightAI/
├── app.py                 # Streamlit UI (5 tabs)
├── agent.py               # Hindsight + Groq logic: check_risk, record_outcome, lessons
├── seed.py                # Loads data/deploys.json into the Hindsight memory bank
├── data/
│   ├── deploys.json       # 30 sample deployments across 5 services
│   └── demo_inputs.md     # Sample changes to try in the demo
├── .streamlit/config.toml # Dark theme
├── requirements.txt
├── .env.example           # Template for API keys
├── HINDSIGHT.md           # How Hindsight memory is used
└── README.md
```

---

## Setup

**Requirements:** Python 3.11+ (developed on 3.14), a [Groq API key](https://console.groq.com/), and a Hindsight instance, either [Hindsight Cloud](https://ui.hindsight.vectorize.io) or the [open-source version](https://github.com/vectorize-io/hindsight).

### 1. Clone and install

```bash
git clone https://github.com/saihruthik2007/PreflightAI.git
cd PreflightAI
python -m venv .venv
```

Activate the virtual environment:

```bash
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 2. Add your keys

Copy `.env.example` to `.env` and fill in your values:

```
GROQ_API_KEY=your-groq-api-key
HINDSIGHT_API_KEY=your-hindsight-api-key
HINDSIGHT_BASE_URL=https://your-hindsight-instance-url
```

### 3. Seed the memory bank

```bash
python seed.py
```

This stores all 30 records from `data/deploys.json` in the `preflight-deploys-v2` bank. If it stops partway (for example because of a network error), set `START` at the top of `seed.py` to the record number it printed, then run it again.

### 4. Run the app

```bash
streamlit run app.py
```

Open http://localhost:8501.

---

## Try it

Paste one of these into **OFF vs ON Compare** and look at the difference:

- `Add a NOT NULL column with a default value to the orders table`
- `Scale payments retry workers from 10 to 30 pods`
- `Rename the SMTP API key env var in the notifications service`

With memory **off**, you get generic advice. With memory **on**, the agent cites the matching past incident from your history and gives you the fix that worked.

Then test the learning loop:

1. Record a new failure in **Record Outcome** (for example, a Redis eviction storm after changing `maxmemory-policy`).
2. Run a Risk Check on a similar Redis change.
3. The new incident now shows up in **Recalled memories** and shapes the verdict.

---

## Sample data

`data/deploys.json` contains 30 realistic deployments from June to November 2026 across five services: `orders`, `payments`, `search`, `notifications` and `auth`. There are 17 failures and 13 successes. Each failure has a real-looking error log, root cause and fix, such as PostgreSQL `SQLSTATE 53300` connection exhaustion, `ACCESS EXCLUSIVE` lock timeouts and missing Kubernetes secrets.

---

## Roadmap

- Run PreFlightAI as a CI step or GitHub Action that comments on pull requests
- Auto-record outcomes from CI/CD webhooks instead of by hand
- Per-service memory banks and team-level lessons

---

## License

See [LICENSE](LICENSE).
