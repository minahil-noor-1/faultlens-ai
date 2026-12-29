from pathlib import Path
import os
from dotenv import load_dotenv
from .public_demo import PUBLIC_DEMO

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / ".env")
DATA = ROOT / "datasets"
DB = Path(os.getenv("FAULTLENS_DB", str(ROOT / "runtime" / "faultlens.sqlite3")))
DB.parent.mkdir(parents=True, exist_ok=True)
DEFAULT_PROVIDER = "demo" if PUBLIC_DEMO else os.getenv("LLM_PROVIDER", "demo").lower()
DEFAULT_MODELS = {"demo": "rule-engine-v1", "groq": os.getenv("GROQ_MODEL", "llama-3.1-8b-instant"), "openrouter": os.getenv("OPENROUTER_MODEL", "openrouter/free")}
KEYS = {"groq": "GROQ_API_KEY", "openrouter": "OPENROUTER_API_KEY"}
ENDPOINTS = {"groq": "https://api.groq.com/openai/v1/chat/completions", "openrouter": "https://openrouter.ai/api/v1/chat/completions"}
TIMEOUT = float(os.getenv("LLM_TIMEOUT_SECONDS", "45"))
MODES = {"direct":"Input–Output", "cot":"Zero-shot CoT", "few_shot":"Few-shot CoT", "self_consistency":"CoT + Self-Consistency", "tot":"Tree of Thought", "react":"ReAct", "react_reflection":"ReAct + Reflection"}
