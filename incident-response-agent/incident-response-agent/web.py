import json
import os

from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

import auth
import db
import support
from memory import BANK, GENERIC, client, remember

app = FastAPI(title="IncidentIQ")

TEXT = {"type": "string"}
LIST = {"type": "array", "items": TEXT}
SCHEMA = {"type": "object",
          "properties": {"matched": LIST, "root_cause": TEXT, "steps": LIST,
                         "runbook": TEXT, "avoid": LIST},
          "required": ["matched", "root_cause", "steps", "runbook", "avoid"]}


app.include_router(support.router)


class Login(BaseModel):
    name: str = Field(min_length=3, max_length=30)
    password: str = Field(min_length=8, max_length=100)


OPEN = {"/", "/register", "/login"}


@app.middleware("http")
async def require_login(request: Request, call_next):
    request.state.user = auth.who(request.cookies.get("session"))
    if request.url.path not in OPEN and not request.state.user:
        return Response('{"detail":"Please sign in"}', 401, media_type="application/json")
    return await call_next(request)


def signed_in(response, token, error):
    if not token:
        raise HTTPException(400, error)
    response.set_cookie("session", token, httponly=True, samesite="strict")
    return {"ok": True}


@app.post("/register")
def register(u: Login, response: Response):
    return signed_in(response, auth.register(u.name, u.password), "That name is taken.")


@app.post("/login")
def login(u: Login, response: Response):
    return signed_in(response, auth.login(u.name, u.password), "Wrong name or password.")


@app.post("/logout")
def logout(request: Request, response: Response):
    db.run("DELETE FROM sessions WHERE token=?", (request.cookies.get("session"),))
    response.delete_cookie("session")
    return {"ok": True}


@app.get("/me")
def me(request: Request):
    return {"name": request.state.user}


@app.get("/history")
def history(request: Request):
    rows = db.run("SELECT question, answer, at FROM chats WHERE name=? ORDER BY id DESC LIMIT 100",
                  (request.state.user,))
    return [{**r, "answer": json.loads(r["answer"])} for r in rows]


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


@app.get("/dashboard")
def stats():
    return db.dashboard()


@app.post("/diagnose")
async def diagnose(q: Text, request: Request):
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
        db.log("alert", q.text)
        return {"plan": plan, "evidence": evidence, "generic": GENERIC}
    result = await with_memory(work)
    db.run("INSERT INTO chats(name,question,answer) VALUES(?,?,?)",
           (request.state.user, q.text, json.dumps(result)))
    return result


@app.post("/search")
async def search(q: Text):
    async def work(hs):
        found = await hs.arecall(bank_id=BANK, query=q.text)
        return {"memories": [m.text for m in found.results[:12]]}
    return await with_memory(work)


@app.post("/learn")
async def learn(q: Text):
    await with_memory(lambda hs: remember(hs, "Post-mortem: " + q.text))
    db.log("postmortem", q.text)
    return {"saved": True}


@app.post("/outcome")
async def outcome(o: Outcome):
    result = "WORKED" if o.worked else "DID NOT WORK"
    note = f"Incident: {o.text}. Fix tried: {o.fix}. Outcome: the fix {result}."
    await with_memory(lambda hs: remember(hs, note))
    db.log("outcome", o.text, o.fix, int(o.worked))
    return {"saved": True}
