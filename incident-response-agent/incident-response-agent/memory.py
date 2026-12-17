import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from hindsight_client import Hindsight

load_dotenv()
BANK = os.getenv("HINDSIGHT_BANK_ID", "incident-response")
GENERIC = ("No memory: check recent deploys, logs, CPU/memory and dependencies, "
           "then escalate to the service owner.")


def client():
    return Hindsight(
        base_url=os.getenv("HINDSIGHT_API_URL", "https://api.hindsight.vectorize.io"),
        api_key=os.environ["HINDSIGHT_API_KEY"],
    )


async def remember(hs, text, doc_id=None):
    """RETAIN: store a post-mortem or a resolution."""
    await hs.aretain(bank_id=BANK, content=text, document_id=doc_id,
                     context="incident post-mortem",
                     timestamp=datetime.now(timezone.utc))


async def diagnose(hs, alert):
    """RECALL similar incidents, then REFLECT to suggest a fix."""
    found = await hs.arecall(bank_id=BANK, query=alert)
    if not found.results:
        return "No similar incident in memory. " + GENERIC
    answer = await hs.areflect(
        bank_id=BANK, budget="mid",
        query=(f"New production alert: {alert}\n"
               "Using only past incidents, give: similar incident IDs, likely root cause, "
               "numbered fix steps, the runbook that worked, and what did NOT work. "
               "If nothing really matches, say so. Under 200 words."))
    evidence = "\n".join(f"- {m.text}" for m in found.results[:3])
    return f"{answer.text}\n\nRecalled from memory:\n{evidence}"


async def handle(hs, text):
    """'resolved: ...' teaches the agent; anything else is a new alert."""
    text = text.strip()
    if text.lower().startswith("resolved:"):
        note = text[len("resolved:"):].strip()
        if not note:
            return "Add the details: resolved: <service, cause, fix, runbook>"
        await remember(hs, "Resolved incident: " + note)
        return "Saved. I will use this for similar incidents."
    if not text:
        return "Paste an alert, or send: resolved: <what fixed it>"
    return await diagnose(hs, text)
