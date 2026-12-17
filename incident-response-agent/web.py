import os

from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from memory import BANK, GENERIC, client, remember

app = FastAPI(title="Recall - Incident Memory")

TEXT = {"type": "string"}
LIST = {"type": "array", "items": TEXT}
SCHEMA = {"type": "object",
          "properties": {"matched": LIST, "root_cause": TEXT, "steps": LIST,
                         "runbook": TEXT, "avoid": LIST},
          "required": ["matched", "root_cause", "steps", "runbook", "avoid"]}


class Text(BaseModel):
    text: str = Field(min_length=5, max_length=4000)


class Outcome(Text):
    fix: str = Field(min_length=3, max_length=2000)
    worked: bool


async def with_memory(action):
    hs = client()
    try:
        return await action(hs)
    except Exception as e:
        print(repr(e))
        raise HTTPException(502, "Memory service error. Please retry.")
    finally:
        await hs.aclose()


@app.get("/")
def home():
    return FileResponse("index.html")


@app.get("/config")
def config():
    return {"band_url": os.getenv("BAND_ROOM_URL", "https://band.ai")}


@app.post("/diagnose")
async def diagnose(q: Text):
    async def work(hs):
        found = await hs.arecall(bank_id=BANK, query=q.text)
        evidence = [m.text for m in found.results[:5]]
        plan = None
        if evidence:
            answer = await hs.areflect(
                bank_id=BANK, budget="mid", response_schema=SCHEMA,
                query=(f"New production alert: {q.text}\nUse only past incidents. "
                       "matched = IDs or names of truly similar incidents (empty if none). "
                       "avoid = fixes that failed before. Weigh reported outcomes: "
                       "prefer fixes that WORKED, never recommend ones that DID NOT WORK."))
            plan = answer.structured_output or {"root_cause": answer.text}
        return {"plan": plan, "evidence": evidence, "generic": GENERIC}
    return await with_memory(work)


@app.post("/search")
async def search(q: Text):
    async def work(hs):
        found = await hs.arecall(bank_id=BANK, query=q.text)
        return {"memories": [m.text for m in found.results[:12]]}
    return await with_memory(work)


@app.post("/learn")
async def learn(q: Text):
    await with_memory(lambda hs: remember(hs, "Post-mortem: " + q.text))
    return {"saved": True}


@app.post("/outcome")
async def outcome(o: Outcome):
    result = "WORKED" if o.worked else "DID NOT WORK"
    note = f"Incident: {o.text}. Fix tried: {o.fix}. Outcome: the fix {result}."
    await with_memory(lambda hs: remember(hs, note))
    return {"saved": True}
