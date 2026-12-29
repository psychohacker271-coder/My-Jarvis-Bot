"""Cloud API prototype. Do not expose without TLS and managed authentication."""
import os, hmac
import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field
from nexora_cloud_state import State, AGENTS
from nexora_remote_brain import RemoteBrain

@asynccontextmanager
async def lifespan(app):
    yield

app=FastAPI(title="NEXORA Cloud",lifespan=lifespan)
state=State(os.getenv("NEXORA_STATE_PATH","nexora-state.db"))
class Selection(BaseModel):
    agent:str
class Chat(BaseModel):
    message:str=Field(min_length=1,max_length=16000,pattern=r"\S")
def identity(authorization:str|None):
    expected=os.getenv("NEXORA_USER_TOKEN")
    if not expected:
        raise HTTPException(503,"Authentication not configured")
    if not authorization or not hmac.compare_digest(authorization,"Bearer "+expected):
        raise HTTPException(401,"Unauthorized")
    return os.getenv("NEXORA_USER_ID","owner")
@app.get("/health")
def health():
    return {"status":"ok","provider_configured":all(os.getenv(k) for k in ("NEXORA_PROVIDER_URL","NEXORA_PROVIDER_KEY","NEXORA_PROVIDER_MODEL"))}
@app.get("/assistants")
def assistants(authorization:str|None=Header(None)):
    identity(authorization)
    return {"assistants":AGENTS}
@app.get("/devices/{device}/assistant")
def current(device:str,authorization:str|None=Header(None)):
    return {"agent":state.selected(identity(authorization),device)}
@app.put("/devices/{device}/assistant")
def select(device:str,body:Selection,authorization:str|None=Header(None)):
    try: return {"agent":state.select(identity(authorization),device,body.agent)}
    except ValueError as e: raise HTTPException(400,str(e))
@app.get("/devices/{device}/history")
def history(device:str,limit:int=30,authorization:str|None=Header(None)):
    user=identity(authorization)
    try:
        agent=state.selected(user,device)
        return {"agent":agent,"messages":state.history(user,agent,limit)}
    except ValueError as e:
        raise HTTPException(400,str(e))

@app.post("/devices/{device}/chat")
async def chat(device:str,body:Chat,authorization:str|None=Header(None)):
    user=identity(authorization)
    try: agent=state.selected(user,device)
    except ValueError as e: raise HTTPException(400,str(e))
    if not all(os.getenv(k) for k in ("NEXORA_PROVIDER_URL","NEXORA_PROVIDER_KEY","NEXORA_PROVIDER_MODEL")):
        raise HTTPException(503,"Remote brain not configured")
    history=state.history(user,agent,20)
    system={"role":"system","content":f"You are {agent}, a helpful, age-appropriate AI assistant. Never claim to have performed actions you did not perform."}
    try:
        reply=await asyncio.wait_for(RemoteBrain().reply([system,*history,{"role":"user","content":body.message}]),timeout=65)
    except Exception:
        raise HTTPException(502,"Remote brain unavailable")
    if not isinstance(reply,str) or not reply.strip():
        raise HTTPException(502,"Empty remote reply")
    state.append(user,agent,"user",body.message)
    state.append(user,agent,"assistant",reply)
    return {"agent":agent,"reply":reply}
