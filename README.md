# 🧾 ClaimProof

**Every claim in an ad needs a receipt.** ClaimProof reads ad copy line by line and shows the approved fact that proves each claim, or stops the ad.

**[▶ Try it live](https://claimproof.streamlit.app/)** · [![CI](https://github.com/ArunVijayNura/claimproof/actions/workflows/ci.yml/badge.svg)](https://github.com/ArunVijayNura/claimproof/actions/workflows/ci.yml)

![An ad checked line by line](docs/img/check.png)

> "Strideon" is a made-up fitness app. Its facts, prices and studies are fictional.

## The product question

AI tools can write hundreds of ad variants in minutes. One wrong promise ("30-day free trial" when it is 14) can get an ad rejected, an account flagged, or a customer cheated. Nobody can read every variant. **How do you let good ads through fast without letting a false claim out?**

## What I found

Searching for matching evidence is the easy part. **Evidence on the same topic is not proof.** "Refunds on monthly plans too" sits right next to the refund policy, and it is false.

Results on 86 lines that were not used for tuning:

| Test set | Method | Bad claims let through | Good claims made to wait |
|---|---|--:|--:|
| Ordinary wording | Search + rules | 0 of 24 | 0 of 22 |
| Ordinary wording | + proof check | 0 of 24 | 5 of 22 |
| **Tricky wording** | Search + rules | **11 of 23** | 2 of 17 |
| **Tricky wording** | + proof check | **0 of 23** | 6 of 17 |

1. **An easy test would have fooled me.** On ordinary wording, search and rules looked perfect. On wording written to fool it, nearly half the bad claims got through.
2. **Safety has a price.** The proof check stops them, but 11 of 39 good claims now wait for a person. That is a product decision, not a technical one, and it is one number to change.

## How it works

```mermaid
flowchart LR
  A[Ad copy] --> B[Split into claims]
  B --> C[Find evidence<br/>words + meaning]
  C --> D[Rules: numbers, market,<br/>expiry, banned claims]
  D --> E[Proof check:<br/>does it prove this?]
  E -->|yes| F[✅ Runs, with receipt]
  D -->|no| G[❌ Fix first, with reason]
  E -->|not sure| H[👤 A person decides]
```

- **Evidence has an owner's limits:** each fact can have a market and an end date, so an old offer can't be reused.
- **Runs on a normal CPU** with three small open models. No API key, and ad copy never leaves the machine.

![Ten ads checked together](docs/img/batch.png)

## Try it

```bash
git clone https://github.com/ArunVijayNura/claimproof && cd claimproof
pip install -e ".[app,dev]"
streamlit run app/app.py             # downloads about 250 MB of models once
pytest -m "not models"               # fast tests; plain `pytest` also runs the real models
python -m claimproof.evaluate 0.6    # rebuild the results table
```

API: `uvicorn claimproof.api:create_app --factory`, then `POST /v1/check` with `{"ad": "...", "market": "IN"}`.

## Product docs

- [PRD](docs/PRD.md): users, requirements, metrics, launch plan
- [Decisions and limits](docs/DECISIONS.md): what I chose, what I rejected, and what this does not prove

MIT licence.
