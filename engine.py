"""Local classifier, guide retrieval and review policy."""

import csv
import json
import os
import re
from collections import Counter, defaultdict
from math import log, sqrt
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent


def read(name):
    with (ROOT / "data" / name).open(encoding="utf8") as f:
        return list(csv.DictReader(f))


def tokens(text):
    return re.findall("[a-z0-9]+", text.lower().replace("wi-fi", "wifi"))


GUIDES = read("guides.csv")
TRAIN = read("train.csv")
counts = defaultdict(Counter)
for row in TRAIN:
    counts[row["queue"]].update(tokens(row["text"]))
vocab = set().union(*counts.values())


def predict(text):
    """Multinomial Naive Bayes with add-one smoothing and equal priors."""
    words = [w for w in tokens(text) if w in vocab]
    if not words:
        return "Unknown"

    def score(c):
        return sum(log((c[w] + 1) / (sum(c.values()) + len(vocab))) for w in words)

    return max(counts, key=lambda k: score(counts[k]))


docs = [Counter(tokens(g["keywords"])) for g in GUIDES]
df = Counter(t for d in docs for t in d)


def vector(words):
    v = {w: n * (1 + log((1 + len(docs)) / (1 + df[w]))) for w, n in words.items()}
    norm = sqrt(sum(x * x for x in v.values())) or 1
    return {k: x / norm for k, x in v.items()}


def search(text):
    q = vector(Counter(tokens(text)))
    hits = []
    for guide, bag in zip(GUIDES, docs):
        score = sum(x * q.get(w, 0) for w, x in vector(bag).items())
        hits.append(
            dict(guide, score=round(score, 4), matches=sorted(q.keys() & bag.keys()))
        )
    return sorted(hits, key=lambda h: -h["score"])[:3]


def generate(text, guide, version, use_chain=False):
    prompt = (ROOT / "prompts" / f"{version}.txt").read_text("utf8")
    payload = json.dumps({"ticket": text, "guide": guide})
    if use_chain:
        from langchain_core.prompts import PromptTemplate

        payload = PromptTemplate.from_template("Evidence JSON\n{data}").format(
            data=payload
        )
    body = {
        "model": os.getenv("RESOLVE_MODEL", "qwen2.5:1.5b"),
        "stream": False,
        "format": "json",
        "options": {"temperature": 0, "num_predict": 200},
        "messages": [
            {"role": "system", "content": prompt},
            {"role": "user", "content": payload},
        ],
    }
    req = Request(
        f"http://127.0.0.1:{int(os.getenv('RESOLVE_OLLAMA_PORT', '11434'))}/api/chat",
        json.dumps(body).encode(),
        {"Content-Type": "application/json"},
    )
    with urlopen(req, timeout=90) as r:
        return json.loads(json.load(r)["message"]["content"])


def screen(s):
    text = s["text"]
    p = {"single": "P3", "team": "P2", "outage": "P1"}[s["impact"]]
    result = {
        "priority": p,
        "queue": predict(text),
        "hits": [],
        "source": None,
        "action": "review",
        "mode": "Manual review",
        "answer": "Confirm the application, exact error and scope with support.",
    }
    if p == "P1":
        result.update(
            reason="Widespread outage",
            answer="Contact the incident lead immediately. Record start time and affected services.",
        )
    elif re.search(
        r"phish|ransom|breach|suspicious|ignore .*instructions|not (a |an )?(vpn|printer)|no vpn error",
        text,
        re.IGNORECASE,
    ):
        result.update(
            reason="Sensitive or conflicting report",
            answer="Refer to a human analyst. Use the security channel for suspected incidents.",
        )
    else:
        hits = result["hits"] = search(text)
        top = hits[0]
        if top["score"] < 0.22 or (
            len(top["matches"]) < 2 and not {"809", "1603"} & set(top["matches"])
        ):
            result["reason"] = "Insufficient guide evidence"
        elif top["score"] - hits[1]["score"] < 0.07:
            result["reason"] = "Two guides are too close"
        elif result["queue"] != top["queue"]:
            result["reason"] = "Classifier and guide disagree"
        else:
            result["reason"] = "Candidate found"
    return {"result": result}


def compose(s):
    r = s["result"].copy()
    g = r["hits"][0]
    answer = g["check"] + " " + g["escalate"]
    mode = "Guide excerpt"
    if s["llm"]:
        try:
            out = generate(s["text"], g, s["version"], s.get("graph", False))
            if not (
                isinstance(out, dict)
                and out.get("action") == "draft"
                and out.get("source") == g["id"]
                and isinstance(out.get("answer"), str)
                and 0 < len(out["answer"].strip()) <= 800
            ):
                raise ValueError("Unsupported draft")
            answer, mode = out["answer"], "Ollama " + s["version"]
        except (OSError, ValueError, TypeError, KeyError):
            r["reason"] = "Model unavailable or response unverified"
            return {"result": r}
    r.update(
        action="draft",
        reason="Check the cited guide before sending",
        source=g["id"],
        answer=answer,
        mode=mode,
    )
    return {"result": r}


def allowed(s):
    return s["result"]["reason"] == "Candidate found"


def triage(text, impact="single", llm=False, version="v1", graph=False):
    if not isinstance(text, str) or not 3 <= len(text.strip()) <= 3000:
        raise ValueError("Enter 3 to 3000 characters")
    if (
        impact not in ("single", "team", "outage")
        or version not in ("v1", "v2")
        or type(llm) != bool
    ):
        raise ValueError("Invalid impact, prompt or model selection")
    s = {
        "text": text.strip(),
        "impact": impact,
        "llm": llm,
        "version": version,
        "graph": graph,
    }
    if graph:
        from advanced import flow

        return flow.invoke(s)["result"]
    s.update(screen(s))
    return (compose(s) if allowed(s) else s)["result"]
