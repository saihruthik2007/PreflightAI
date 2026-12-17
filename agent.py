import os, json
from dotenv import load_dotenv
from groq import Groq
from hindsight_client import Hindsight

load_dotenv()
BANK = "preflight-deploys-v2"

def memory():
    return Hindsight(base_url=os.environ["HINDSIGHT_BASE_URL"],
                     api_key=os.environ["HINDSIGHT_API_KEY"], timeout=120.0)

def check_risk(change_text, use_memory=True):
    memories = []
    if use_memory:
        found = memory().recall(bank_id=BANK, query=change_text)
        memories = [r.text for r in found.results][:8]

    prompt = f"""You review deployments for risk.
Planned change: {change_text}
Past incidents: {memories or "none available"}
Reply in JSON with keys: risk (Low, Medium or High), reasons (list of strings), fix (string).
Only cite incidents listed above."""

    reply = Groq().chat.completions.create(
        model="openai/gpt-oss-120b",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
    )
    result = json.loads(reply.choices[0].message.content)
    result["recalled_memories"] = memories
    return result

def record_outcome(change_text, success, notes):
    status = "succeeded" if success else "failed"
    memory().retain(bank_id=BANK,
                    content=f"Deployment {status}. Change: {change_text}. Notes: {notes}")


def lessons():
    answer = memory().reflect(
        bank_id=BANK,
        query="What recurring causes of deployment failure do you see, and how can we prevent them?")
    return answer.text