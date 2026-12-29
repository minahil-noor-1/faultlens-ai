import json, os, time, re
import httpx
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

class Client:
    def __init__(self, provider="demo",model=None,transport=None):
        self.provider=provider
        self.model=settings(provider,model)
        self.key=os.getenv(KEYS.get(provider,""),"")
        self.transport=transport
        if provider!="demo" and not self.key: raise ProviderError(f"Configure {KEYS[provider]} in the project .env file, then restart.")
    def invoke(self, system, payload, temperature=0.2):
        if self.provider=="demo": raise ProviderError("Demo decisions must use local rules.")
        messages=[{"role":"system","content":system},{"role":"user","content":json.dumps(payload,ensure_ascii=False)}]
        body={"model":self.model,"messages":messages,"temperature":temperature,"max_tokens":600}
        start=time.perf_counter()
        try:
            with httpx.Client(timeout=TIMEOUT,transport=self.transport) as http:
                reply=http.post(ENDPOINTS[self.provider],headers={"Authorization":f"Bearer {self.key}","Content-Type":"application/json"},json=body)
                if reply.status_code==429: raise ProviderError("Provider rate limit reached. Wait or choose another available free provider/model.")
                if reply.status_code in (401,403): raise ProviderError("Provider rejected the API key or access to this model.")
                if reply.status_code>=400: raise ProviderError(f"Provider HTTP {reply.status_code}. Check model availability and account limits.")
                data=reply.json()
        except httpx.TimeoutException as e: raise ProviderError("LLM request timed out. Try a faster available model.") from e
        except httpx.HTTPError as e: raise ProviderError("Provider connection failed.") from e
        try:
            content=data["choices"][0]["message"]["content"]
            if not isinstance(content,str): raise ValueError("Empty response")
            s=content.strip()
            if s.startswith("```"): s=re.sub(r"^```(?:json)?\s*|\s*```$","",s,flags=re.I)
            parsed=json.loads(s)
            if not isinstance(parsed,dict): raise ValueError("Expected object")
        except (ValueError,KeyError,IndexError,TypeError) as e:
            raise ProviderError("Model did not return a valid JSON object. Try another model; no result was invented.") from e
        usage=data.get("usage") or {}
        return parsed,{"provider":self.provider,"requested_model":self.model,"actual_model":data.get("model",self.model),"prompt_tokens":usage.get("prompt_tokens"),"completion_tokens":usage.get("completion_tokens"),"seconds":round(time.perf_counter()-start,3)}
