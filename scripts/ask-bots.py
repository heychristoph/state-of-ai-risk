"""Asks outside AI forecasters the one headline question in data/bot-questions.json and stores each
answer in data/forecasts.json as source "bot". Every forecaster is one source in the headline average.

Forecasters, each used only if its secret is set:
  LIGHTNINGROD_API_KEY                           Lightning Rod's forecasting-tuned Foresight model.
  CLOUDFLARE_AI_TOKEN + CLOUDFLARE_ACCOUNT_ID    Frontier models through Cloudflare AI Gateway, each
                                                 prompted with the Metaculus open-source template bot's
                                                 prompt, median of 3 runs. One vote per model.
Options (environment):
  BOT_MODELS          comma list of provider/model ids for the gateway. Claude is asked in a fresh session
                      without project context instead, and recorded by hand.
  BOT_RESEARCH_MODEL  a gateway model with built-in web search, used to write a research brief first.
Usage: python3 scripts/ask-bots.py [--dry]
Standard library only. A forecaster that has already answered is skipped.
"""
import datetime, json, os, re, statistics, sys, urllib.request

LR_KEY = os.environ.get("LIGHTNINGROD_API_KEY")
CF_TOKEN, CF_ACCOUNT = os.environ.get("CLOUDFLARE_AI_TOKEN"), os.environ.get("CLOUDFLARE_ACCOUNT_ID")
LR_BASE = os.environ.get("LIGHTNINGROD_BASE", "https://api.lightningrod.ai/v1")
CF_BASE = os.environ.get("CLOUDFLARE_AI_BASE", f"https://api.cloudflare.com/client/v4/accounts/{CF_ACCOUNT}/ai/v1")
MODELS = [m for m in os.environ.get("BOT_MODELS", "openai/gpt-5.5,google-ai-studio/gemini-3-pro,xai/grok-5").split(",") if m]
RESEARCH = os.environ.get("BOT_RESEARCH_MODEL", "")
RUNS = 3
dry = "--dry" in sys.argv
today = datetime.date.today().isoformat()
PATH, WHY = "data/forecasts.json", "data/bot-runs.json"


def call(url, key, body=None):
    req = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json", "User-Agent": "state-of-ai-risk bots"})
    with urllib.request.urlopen(req, timeout=600) as r:
        return json.load(r)


def text(res):
    return res["choices"][0]["message"].get("content") or ""


# The Metaculus template bot's binary prompt (forecasting-tools, TemplateBot).
def prompt(q, research):
    return f"""You are a professional forecaster interviewing for a job.

Your interview question is:
{q['question']}

Question background:
{q['background']}

This question's outcome will be determined by the specific criteria below. These criteria have not yet been satisfied:
{q['resolution_criteria']}

{q['fine_print']}

Question resolves on: {q['resolves']}

{"Your research assistant says:" + chr(10) + research if research else ""}

Today is {today}.

Before answering you write:
(a) The time left until the outcome to the question is known.
(b) The status quo outcome if nothing changed.
(c) A brief description of a scenario that results in a No outcome.
(d) A brief description of a scenario that results in a Yes outcome.

You write your rationale remembering that good forecasters put extra weight on the status quo outcome since the world changes slowly most of the time.

The last thing you write is your final answer as: "Probability: ZZ%", 0-100"""


def whole(q):
    return "\n\n".join([q["question"], "Background: " + q["background"], "Resolution criteria:\n" + q["resolution_criteria"], "Fine print:\n" + q["fine_print"]])


def probability(s):
    m = re.findall(r"Probability:\s*([0-9]+(?:\.[0-9]+)?)\s*%", s)
    return min(0.999, max(0.0001, float(m[-1]) / 100)) if m else None


def lightningrod_model():
    models = call(f"{LR_BASE}/models", LR_KEY)["data"]
    pick = [m for m in models if "foresight" in (m.get("id", "") + m.get("name", "")).lower()] or models
    return pick[-1]["id"], pick[-1].get("name") or pick[-1]["id"]


def ask_lightningrod(q, model):
    body = {"model": model, "answer_type": "binary", "messages": [{"role": "user", "content": whole(q)}]}
    msg = call(f"{LR_BASE}/chat/completions", LR_KEY, body)["choices"][0]["message"]
    m = re.search(r"<answer>\s*([0-9.]+)\s*</answer>", msg.get("content") or "")
    return (min(0.999, max(0.0001, float(m.group(1)))) if m else None), (msg.get("thinking") or msg.get("content") or "")


def ask_gateway(q, model, research):
    outs = [text(call(f"{CF_BASE}/chat/completions", CF_TOKEN, {"model": model, "messages": [{"role": "user", "content": prompt(q, research)}]})) for _ in range(RUNS)]
    ps = [p for p in map(probability, outs) if p is not None]
    return (statistics.median(ps) if ps else None), "\n\n".join(f"## Run {i + 1}\n\n{o}" for i, o in enumerate(outs))


def brief(q):
    if not RESEARCH:
        return ""
    return text(call(f"{CF_BASE}/chat/completions", CF_TOKEN, {"model": RESEARCH, "messages": [{"role": "user", "content": "You are an assistant to a superforecaster. Search the web and write a concise, dated rundown of the most relevant news and evidence for this question. Do not forecast.\n\n" + whole(q)}]}))


def label(model):
    return f"Metaculus Bot ({model.split('/')[-1]})"


def main():
    store = json.load(open(PATH))
    have = {f["id"] for f in store}
    qs = json.load(open("data/bot-questions.json"))
    bots = []
    if LR_KEY:
        mid, name = lightningrod_model()
        bots.append(("lightningrod", "lightningrod", name, f"Lightning Rod {name}", "https://www.lightningrod.ai/models", "Forecasting-tuned model", lambda q, r, mid=mid: ask_lightningrod(q, mid)))
    if CF_TOKEN and CF_ACCOUNT:
        for model in MODELS:
            bots.append(("metaculus-bot-" + re.sub(r"[^a-z0-9]+", "-", model.split("/")[-1].lower()), "metaculus-bot", model.split("/")[-1], label(model), "https://github.com/Metaculus/metac-bot-template", f"Median of {RUNS} runs" + (", with web research" if RESEARCH else ", no web research"), lambda q, r, model=model: ask_gateway(q, model, r)))
    if not bots:
        sys.exit("No forecaster secret is set (LIGHTNINGROD_API_KEY, or CLOUDFLARE_AI_TOKEN with CLOUDFLARE_ACCOUNT_ID). Nothing asked.")
    print("forecasters:", ", ".join(b[1] for b in bots), "| questions:", len(qs))
    if dry:
        return
    try:
        why = json.load(open(WHY))
    except FileNotFoundError:
        why = []
    got = missed = 0
    for q in qs:
        todo = [b for b in bots if f"{b[0]}-{q['key']}" not in have]
        if not todo:
            continue
        research = brief(q) if any(b[0] != "lightningrod" for b in todo) else ""
        for slug, bot, model, who, url, n, ask in todo:
            try:
                p, rationale = ask(q, research)
            except Exception as e:  # one failing model must not lose the others
                print(f"  {who} failed on {q['key']}: {e}")
                p = None
            if p is None:
                missed += 1
                continue
            e = {"id": f"{slug}-{q['key']}", "source": "bot", "who": who, "title": q["question"], "url": url, "ref": q["key"], "value": round(p, 4), "n": n, "read": today, "maps": ["headline"], "trust": "fair", "note": "Asked the 10-year question directly.", "event": "AI causes an existential catastrophe", "pool": ["headline"]}
            store.append(e)
            # The full write-up of every run is kept: the forecaster's page shows it.
            why.append({"id": e["id"], "bot": bot, "date": today, "model": model, "value": e["value"], "setup": n, "research": research if bot != "lightningrod" else "", "answer": rationale})
            got += 1
        # Save after every question so a stop loses nothing that was paid for.
        json.dump(store, open(PATH, "w"), indent=2, ensure_ascii=False); open(PATH, "a").write("\n")
        json.dump(why, open(WHY, "w"), indent=2, ensure_ascii=False); open(WHY, "a").write("\n")
    print(f"bots: {got} answers stored, {missed} missing")


main()
