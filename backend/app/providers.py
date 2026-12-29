"""Bounded, observable provider recovery; never silently substitute an offline answer."""
import json, os, time, re
import httpx
from .public_demo import PUBLIC_DEMO
from .config import ENDPOINTS, KEYS, DEFAULT_MODELS, TIMEOUT

class ProviderError(RuntimeError): pass
class Cancelled(RuntimeError): pass

def settings(provider, model=None):
    if provider not in DEFAULT_MODELS: raise ProviderError("Unknown provider")
    model=(model or DEFAULT_MODELS[provider]).strip()
    if provider=="demo": model=DEFAULT_MODELS["demo"]
    if not model or len(model)>160: raise ProviderError("Invalid model identifier")
    if provider=="openrouter" and not(model.endswith(":free") or model=="openrouter/free"):
        raise ProviderError("Choose an OpenRouter free model ID ending in :free or openrouter/free.")
    return model

def parse_object(content):
    if not isinstance(content,str) or not content.strip():raise ValueError("empty response")
    s=content.strip()
    s=re.sub(r"<think>.*?</think>","",s,flags=re.S|re.I).strip()
    try:
        out=json.loads(s)
        if isinstance(out,dict):return out
    except ValueError:pass
    # Accept a single unambiguous complete object in fenced or surrounding prose.
    # Never invent missing quotes, braces, values or a diagnosis.
    decoder=json.JSONDecoder(); found=[]; pos=0
    while pos<len(s):
        i=s.find("{",pos)
        if i<0:break
        try:
            obj,end=decoder.raw_decode(s,i)
            if isinstance(obj,dict):found.append(obj)
            pos=end
        except ValueError:
            # a broken outer object must not be salvaged by taking its nested object
            raise ValueError("invalid or truncated JSON")
    if len(found)!=1:raise ValueError("expected exactly one JSON object")
    return found[0]

class Client:
    def __init__(self, provider="demo",model=None,transport=None):
        if PUBLIC_DEMO and provider!="demo": raise ProviderError("The hosted demo uses only the offline rule engine. Cloud providers remain available in the local app.")
        self.provider=provider
        self.model=settings(provider,model)
        self.key=os.getenv(KEYS.get(provider,""),"")
        self.transport=transport
        if provider!="demo" and not self.key: raise ProviderError(f"Configure {KEYS[provider]} in the project .env file, then restart.")
    def invoke(self, system, payload, temperature=0.2, *, validate=None, on_attempt=None, cancel=None):
        if self.provider=="demo": raise ProviderError("Demo decisions must use local rules.")
        messages=[{"role":"system","content":system},{"role":"user","content":json.dumps(payload,ensure_ascii=False)}]
        start=time.perf_counter(); attempts=[]; structured=True; limit=1200; reason=""
        cancel=cancel or (lambda:False); on_attempt=on_attempt or (lambda _:None)
        def guard():
            if cancel():raise Cancelled("Execution cancelled.")
        def wait(seconds):
            deadline=time.monotonic()+seconds
            while time.monotonic()<deadline:
                guard();time.sleep(min(.2,max(0,deadline-time.monotonic())))
        for i in range(1,5):
            guard(); status=None; usage={}; actual=None; retry_wait=0
            body={"model":self.model,"messages":messages,"temperature":temperature,"max_tokens":limit}
            if structured:body["response_format"]={"type":"json_object"}
            if structured and self.provider=="groq" and self.model.startswith("openai/gpt-oss"):
                body["reasoning_effort"]="low"
            if reason and reason.startswith("Output"):
                body["messages"]=[{"role":"system","content":system+" Previous response did not pass validation. Return ONLY the requested JSON object, with exact field names, valid identifiers and correct types. Keep summaries concise."},messages[1]]
                body["temperature"]=0.1
            try:
                with httpx.Client(timeout=TIMEOUT,transport=self.transport) as http:
                    reply=http.post(ENDPOINTS[self.provider],headers={"Authorization":f"Bearer {self.key}","Content-Type":"application/json"},json=body)
                guard();status=reply.status_code
                if status in (401,403):raise ProviderError("Provider rejected the API key or model access. Check Settings and the configured key.")
                if status==429:
                    reason="Provider rate limit reached."
                    try:retry_wait=float(reply.headers.get("Retry-After","1"))
                    except ValueError:retry_wait=1
                    if retry_wait>8:
                        on_attempt({"attempt":i,"status":"exhausted","http_status":429,"reason":"Provider requested a longer quota reset."})
                        raise ProviderError("Provider rate limit reached; retry after the provider quota resets or select another model.")
                    retry_wait=max(.25,retry_wait)
                elif status in (400,422) and structured:
                    # Some models/providers reject JSON mode; retry once without it.
                    structured=False;reason="Structured JSON mode rejected; retrying with explicit JSON instructions."
                elif status>=500 or status in (408,409):
                    reason=f"Provider HTTP {status}: temporary service failure.";retry_wait=min(4,i)
                elif status>=400:
                    raise ProviderError(f"Provider HTTP {status}. Check model availability, account quota and model identifier in Settings.")
                else:
                    try:
                        data=reply.json()
                        usage=data.get("usage") or {};actual=data.get("model",self.model)
                        choice=data["choices"][0]
                        if choice.get("finish_reason") in ("length","max_tokens"):
                            limit=min(3600,limit*2);raise ValueError("response truncated")
                        out=parse_object(choice["message"].get("content"))
                        if validate:validate(out)
                    except (ValueError,KeyError,IndexError,TypeError,AttributeError,ProviderError) as e:
                        reason=f"Output validation failed: {str(e)[:180]}"
                        limit=min(3600,limit*2)
                    else:
                        entry={"attempt":i,"status":"accepted","http_status":status,"actual_model":actual,"prompt_tokens":usage.get("prompt_tokens"),"completion_tokens":usage.get("completion_tokens")}
                        attempts.append(entry);on_attempt(entry)
                        def total(key):
                            return sum(a[key] for a in attempts) if all(isinstance(a.get(key),int) for a in attempts) else None
                        return out,{"provider":self.provider,"requested_model":self.model,"actual_model":actual,"prompt_tokens":total("prompt_tokens"),"completion_tokens":total("completion_tokens"),"seconds":round(time.perf_counter()-start,3),"attempts":attempts,"request_count":len(attempts)}
            except httpx.TimeoutException:
                reason="LLM request timed out.";retry_wait=min(4,i)
            except httpx.HTTPError:
                reason="Provider connection failed.";retry_wait=min(4,i)
            entry={"attempt":i,"status":"retry" if i<4 else "exhausted","http_status":status,"reason":reason,"actual_model":actual,"prompt_tokens":usage.get("prompt_tokens"),"completion_tokens":usage.get("completion_tokens")}
            attempts.append(entry); on_attempt(entry)
            if i<4:wait(retry_wait)
        raise ProviderError(f"{reason} Four bounded attempts exhausted. Retry the run, change model in Settings, or explicitly run offline. No LLM result was invented.")
