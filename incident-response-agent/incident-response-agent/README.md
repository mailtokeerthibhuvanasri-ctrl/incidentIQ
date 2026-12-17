# Incident Response Agent (Band + Hindsight)

An on-call agent that remembers past incidents and suggests the fix that worked.

## Setup (Python 3.11+)
    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env             # Windows: copy .env.example .env

Fill `.env`: your Hindsight API key, and the Agent ID + API key of a
**remote agent** created in Band (band.ai > Agents).

## Run
    python cli.py seed               # load 5 sample post-mortems (once)
    python cli.py "payments-api returning 503, connection slots reserved"
    python band_agent.py             # then add the agent to a Band chat room

## How Hindsight is used
    Band room -> band_agent.py -> memory.py -> Hindsight
- retain: stores post-mortems and every `resolved:` message
- recall: finds similar past incidents
- reflect: reasons over them to suggest cause, steps and runbook

## Demo (learning curve)
1. `python cli.py --no-memory` : generic advice (fixed baseline text).
2. Alert: `search-api OOMKilled every 20 minutes` : expect no real match.
3. `resolved: search-api OOMKilled, unbounded query cache, set max size, RB-MEM-01; adding RAM did not help`
4. Wait a minute, send the alert again: the answer now uses that fix.

Sample incidents are synthetic. The agent only suggests; a human runs the fix.

## Web app
    pip install -r requirements.txt
    python -m uvicorn web:app
Open http://127.0.0.1:8000. It shares the same Hindsight memory as the Band agent.
Optional: set `BAND_ROOM_URL` in `.env` to your Band chat room link.
Runs locally and has no login, so do not expose it publicly as is.
