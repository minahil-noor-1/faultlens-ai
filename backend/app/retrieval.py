"""Local lexical retrieval, no embeddings service or external API required.
Only currently available case records enter the evidence index; SOPs are guidance,
not evidence. The scorer's answer key is never imported here.
"""
from collections import Counter
from math import log
import re
from .data import load
STOP=set("a an the for in of to and or is was are be as on at with from by this that it its".split())
def tokens(text):
    return [x for x in re.findall(r"[a-z0-9]+",text.lower().replace("_"," ")) if x not in STOP]
def rank(query,docs,limit=5):
    if not docs:return []
    bags=[Counter(tokens(d["title"]+" "+d["text"]+" "+d.get("department",""))) for d in docs]
    q=set(tokens(query)); avg=sum(sum(b.values()) for b in bags)/len(bags) or 1
    df={t:sum(t in b for b in bags) for t in q}
    scored=[]
    for d,b in zip(docs,bags):
        score=sum(log(1+(len(bags)-df[t]+.5)/(df[t]+.5))*b[t]*2.2/(b[t]+1.2*(.25+.75*sum(b.values())/avg)) for t in q if b[t])
        scored.append((score,d))
    return [{"id":d["id"],"title":d["title"],"department":d.get("department"),"text":d["text"],"score":round(s,4)} for s,d in sorted(scored,key=lambda p:-p[0]) if s>0][:limit]
KNOWLEDGE=load("knowledge.json")
def knowledge(query,limit=4):
    return rank(query,KNOWLEDGE,limit)
