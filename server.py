from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from datetime import datetime, timezone
import hashlib, os, re, time, json, pathlib

APP_TOKEN = os.getenv("WEBHOOK_TOKEN", "supersecrettoken")  # set this on Render
DEDUP_TTL = 3600
LOG_DIR = pathlib.Path("logs"); LOG_DIR.mkdir(exist_ok=True)
LOG_PATH = LOG_DIR / "notifications.jsonl"

handle_re = re.compile(r'@[A-Za-z0-9_]{1,15}')
ticker_re = re.compile(r'\$[A-Za-z0-9]{2,10}')
eth_re    = re.compile(r'0x[a-fA-F0-9]{40}')
sol_re    = re.compile(r'[1-9A-HJ-NP-Za-km-z]{32,44}')
seen = {}
app = FastAPI()

def now_iso():
    return datetime.now(timezone.utc).isoformat()

def dkey(p: dict):
    s = f"{p.get('package','')}|{p.get('title','')}|{p.get('text','')}|{p.get('posted_at_ms',0)}"
    return hashlib.sha256(s.encode()).hexdigest()

@app.get("/health")
def health():
    return {"ok": True, "time": now_iso()}

@app.post("/webhook")
async def webhook(req: Request):
    if req.headers.get("x-auth") != APP_TOKEN:
        raise HTTPException(401, "bad token")
    payload = await req.json()

    # dedupe
    key = dkey(payload); now = time.time()
    if key in seen and now - seen[key] < DEDUP_TTL:
        return JSONResponse({"status":"duplicate"})
    seen[key] = now

    # log to console and file
    row = {"received_at": now_iso(), "payload": payload}
    print(json.dumps(row, ensure_ascii=False))
    with LOG_PATH.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return JSONResponse({"ok": True})

# local runner (optional)
if __name__ == "__main__":
    import uvicorn, os
    port = int(os.getenv("PORT", "8080"))
    uvicorn.run("server:app", host="0.0.0.0", port=port)
