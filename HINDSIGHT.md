# How PreFlightAI Uses Hindsight Memory

PreFlightAI is a pre-deploy risk gate. You describe a change (or upload a migration, config or diff), and it tells you how risky the change is, why, and what to do about it.

An LLM on its own can only give generic advice like "test your migrations". PreFlightAI is different because it remembers what actually went wrong in *your* deployments. That memory comes from [Hindsight](https://github.com/vectorize-io/hindsight), and it sits at the centre of every feature.

---

## The memory bank

All deployment knowledge is stored in one Hindsight memory bank:

```python
BANK = "preflight-deploys-v2"
```

Each memory is a single deployment: the service, the change, whether it succeeded or failed, the error log, the root cause and the fix. Failures *and* successes are both stored. That way the agent learns which changes are dangerous and which kinds of changes usually go through cleanly.

The bank is filled in two ways:

| Source | How | When |
|---|---|---|
| Historical deploys | `seed.py` stores every record in `data/deploys.json` | Once, at setup |
| New outcomes | **Record Outcome** tab calls `record_outcome()` | After every real deploy |

---

## The three Hindsight operations

PreFlightAI uses all three core Hindsight operations. Each one maps to a step of the deploy lifecycle.

### 1. `retain`: learn from every deploy

After a deploy finishes, the outcome is written back to memory:

```python
def record_outcome(change_text, success, notes):
    status = "succeeded" if success else "failed"
    memory().retain(bank_id=BANK,
                    content=f"Deployment {status}. Change: {change_text}. Notes: {notes}")
```

`seed.py` uses the same call to load the historical incidents, with retries in case of network errors:

```python
memory().retain(bank_id=BANK, content=json.dumps(record))
```

Hindsight pulls the facts and entities (services, tables, error types, fixes) out of each record. Later searches match on meaning, not just on exact words.

### 2. `recall`: remember similar past incidents before shipping

When you check a planned change, PreFlightAI first asks Hindsight for related past deploys:

```python
found = memory().recall(bank_id=BANK, query=change_text)
memories = [r.text for r in found.results][:8]
```

The top 8 memories are passed to the LLM (Groq, `openai/gpt-oss-120b`) as context. The model is told to cite **only** incidents that were actually recalled:

```
Planned change: {change_text}
Past incidents: {memories}
Reply in JSON with keys: risk, reasons, fix.
Only cite incidents listed above.
```

This means the risk score, the reasons and the suggested fix are all based on real history from your team, not invented examples. The recalled memories are also shown in the UI under **Recalled memories**, so the engineer can see exactly what the agent remembered.

### 3. `reflect`: find patterns across all deploys

The **Lessons Learned** panel asks Hindsight to reason over the whole bank:

```python
answer = memory().reflect(
    bank_id=BANK,
    query="What recurring causes of deployment failure do you see, and how can we prevent them?")
```

No single incident answers that question. `reflect` connects incidents across services and months to find recurring failure patterns, such as lock-heavy migrations, connection-pool exhaustion or missing environment variables, and turns them into prevention guidelines.

---

## Memory OFF vs ON

The **OFF vs ON Compare** tab runs the same change twice, once without memory and once with it, and shows the results side by side.

Example change: *"Add a NOT NULL column with a default to the orders table"*

| | Memory OFF | Memory ON |
|---|---|---|
| Risk | Generic, often Medium | High |
| Reasons | "Schema changes can lock tables" | Recalls the 2026-06-28 `orders` incident: `ACCESS EXCLUSIVE` lock on a 45M-row table caused lock timeouts |
| Fix | "Test in staging first" | Add the column as nullable, backfill in batches, then apply the constraint as `NOT VALID`. This is the fix that worked last time |

Without memory, the agent knows about databases in general. With memory, it knows about **your** database and what went wrong with it before.

---

## The learning loop

```
  Plan a change ──► recall ──► risk + fix ──► deploy
        ▲                                        │
        │                                        ▼
   next check  ◄────────── retain ◄──── record outcome
                               │
                               ▼
                         reflect ──► lessons learned
```

Every recorded outcome makes the next check better. A new failure mode the agent has never seen gets flagged the next time a similar change is planned, without retraining a model or writing a new rule.

---

## Learn more

- [Hindsight on GitHub](https://github.com/vectorize-io/hindsight)
- [Hindsight documentation](https://hindsight.vectorize.io/)
- [What is agent memory?](https://vectorize.io/what-is-agent-memory)
