"""Bounded, anonymous browser workspaces for the hosted academic demonstration.

Local single-user operation remains unchanged. A random server-issued HttpOnly
cookie selects an ephemeral workspace; never accept a filesystem path from a user.
Not authentication, production access control, or durable storage.
"""
from __future__ import annotations
import os, secrets, shutil, tempfile, time, threading
from collections import deque
from contextvars import ContextVar
from dataclasses import dataclass, field
from pathlib import Path
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.concurrency import run_in_threadpool

PUBLIC_DEMO = os.getenv("PUBLIC_DEMO", "0") == "1"
MAX_SESSIONS = 32
IDLE_SECONDS = 45 * 60
MAX_BODY = 512 * 1024
COOKIE = "academic_demo_session"
ROOT = Path(tempfile.mkdtemp(prefix="academic-demo-")) if PUBLIC_DEMO else None

@dataclass
class BrowserSession:
    token: str
    directory: Path
    last: float
    in_flight: int = 0
    writes: deque = field(default_factory=deque)
    data: dict = field(default_factory=dict)
    lock: threading.RLock = field(default_factory=threading.RLock)

_sessions: dict[str, BrowserSession] = {}
_lock = threading.RLock()
_heavy = threading.BoundedSemaphore(2)
current: ContextVar[BrowserSession | None] = ContextVar("public_demo_workspace", default=None)

def session_path(name: str, fallback: Path) -> Path:
    if not PUBLIC_DEMO:
        return fallback
    s = current.get()
    if s is None:
        # CLI/test routines may use isolated explicit temporary paths; request
        # handlers must never accidentally fall back to a shared mutable DB.
        raise RuntimeError("No browser demo workspace is active")
    return s.directory / name

def _acquire(cookie: str | None) -> tuple[BrowserSession | None, bool]:
    now = time.monotonic()
    with _lock:
        for key, s in list(_sessions.items()):
            # FaultLens can keep a background job active outside a request.
            if now-s.last>IDLE_SECONDS and s.in_flight==0 and not s.data.get("background",0):
                _sessions.pop(key)
                shutil.rmtree(s.directory, ignore_errors=True)
        s = _sessions.get(cookie or "")
        created = s is None
        if s is None:
            if len(_sessions) >= MAX_SESSIONS:
                return None, False
            token = secrets.token_urlsafe(32)
            directory = ROOT / token
            directory.mkdir(mode=0o700)
            s = BrowserSession(token, directory, now)
            _sessions[token] = s
        s.in_flight += 1
        s.last = now
        return s, created

def _release(s: BrowserSession) -> None:
    with _lock:
        s.in_flight -= 1
        s.last = time.monotonic()

def _allow_write(s: BrowserSession) -> bool:
    with _lock:
        now = time.monotonic()
        while s.writes and now-s.writes[0]>60:
            s.writes.popleft()
        if len(s.writes)>=60:
            return False
        s.writes.append(now)
        return True

def fail(detail: str, status: int) -> JSONResponse:
    return JSONResponse({"detail": detail},status_code=status,headers={"Cache-Control":"no-store"})

class DemoMiddleware:
    """ASGI middleware: workspace context propagates into FastAPI worker threads."""
    def __init__(self, app):
        self.app = app
    async def __call__(self, scope, receive, send):
        if not PUBLIC_DEMO or scope["type"]!="http":
            await self.app(scope,receive,send); return
        req = Request(scope)
        path = req.url.path
        # Health checks and immutable assets do not allocate sessions or wake
        # unused demo state. The HTML root sets the cookie before JS loads.
        if path == "/api/health" or (path not in ("/","/index.html") and not path.startswith("/api/")):
            await self.app(scope,receive,send); return
        if req.method not in ("GET","HEAD","OPTIONS"):
            if req.headers.get("sec-fetch-site") == "cross-site":
                await fail("Cross-site writes are not permitted.",403)(scope,receive,send);return
            origin=req.headers.get("origin")
            if origin:
                from urllib.parse import urlsplit
                try: allowed=urlsplit(origin).netloc.lower()==req.headers.get("host","").lower()
                except ValueError: allowed=False
                if not allowed:
                    await fail("Cross-origin writes are not permitted.",403)(scope,receive,send);return
            try: length=int(req.headers.get("content-length","0"))
            except ValueError: length=-1
            if length<0 or length>MAX_BODY:
                await fail("Request exceeds the public demo size limit.",413)(scope,receive,send);return
            # Buffer bounded input before dispatch; chunked transfer can't evade the limit.
            body=bytearray()
            while True:
                msg=await receive()
                if msg["type"]=="http.disconnect":return
                body.extend(msg.get("body",b""))
                if len(body)>MAX_BODY:
                    await fail("Request exceeds the public demo size limit.",413)(scope,receive,send);return
                if not msg.get("more_body",False):break
            original_receive=receive
            delivered=False
            async def receive():
                nonlocal delivered
                if delivered:return await original_receive()
                delivered=True
                return {"type":"http.request","body":bytes(body),"more_body":False}
        s, created = await run_in_threadpool(_acquire, req.cookies.get(COOKIE))
        if s is None:
            await fail("All demo workspaces are busy. Please return later.",503)(scope,receive,send);return
        key=current.set(s)
        heavy=False
        async def send_response(message):
            if message["type"]=="http.response.start":
                headers=list(message.get("headers",[]))
                headers.append((b"cache-control",b"no-store"))
                headers.append((b"x-content-type-options",b"nosniff"))
                if created:
                    secure = os.getenv("PUBLIC_DEMO_COOKIE_SECURE","1")=="1"
                    value = f"{COOKIE}={s.token}; Path=/; HttpOnly; SameSite=Lax; Max-Age=86400"+("; Secure" if secure else "")
                    headers.append((b"set-cookie",value.encode("ascii")))
                message={**message,"headers":headers}
            await send(message)
        try:
            if req.method not in ("GET","HEAD","OPTIONS") and not _allow_write(s):
                await fail("Demo request limit reached. Wait a minute.",429)(scope,receive,send_response)
            else:
                if path in ("/api/agents/run","/api/mcp/probe","/api/evaluation/run","/api/rag/index","/api/scheduling/auto","/api/reporting/export/pdf","/api/scheduling/print/pdf"):
                    heavy=_heavy.acquire(blocking=False)
                    if not heavy:
                        await fail("The demo is busy processing another request. Try again shortly.",429)(scope,receive,send_response);return
                await self.app(scope,receive,send_response)
        finally:
            if heavy:_heavy.release()
            current.reset(key)
            _release(s)
