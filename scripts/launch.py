"""Launch a localhost-only web server and open browser after health succeeds."""
from pathlib import Path
import sys, threading, time, webbrowser, urllib.request, json
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"backend"))
import uvicorn
def open_when_ready():
    for _ in range(40):
        try:
            with urllib.request.urlopen("http://127.0.0.1:8010/api/health",timeout=.5) as r:
                if json.load(r).get("orchestrator")=="LangGraph":
                    webbrowser.open("http://127.0.0.1:8010/");return
        except Exception:time.sleep(.3)
if __name__=="__main__":
    threading.Thread(target=open_when_ready,daemon=True).start()
    uvicorn.run("app.main:app",host="127.0.0.1",port=8010,log_level="info")
