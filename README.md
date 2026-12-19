# 🛵 Swiggy Support Assistant

[![tests](https://github.com/freerajesh501-ops/swiggy--support--assistant/actions/workflows/tests.yml/badge.svg)](https://github.com/freerajesh501-ops/swiggy--support--assistant/actions/workflows/tests.yml)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![Gemini](https://img.shields.io/badge/LLM-Google%20Gemini-orange)
![License](https://img.shields.io/badge/license-MIT-green)

### [▶ Try the live demo](https://swiggy--support--assistant-m7hbvynem6dt5vkwv5evd5.streamlit.app/)

[![Open in Streamlit](https://static.streamlit.io/badges/streamlit_badge_black_white.svg)](https://swiggy--support--assistant-m7hbvynem6dt5vkwv5evd5.streamlit.app/)

A customer-support AI assistant for food-delivery questions that **answers only from a knowledge base, knows when to hand over to a human, and is measured by an automatic test harness**.

> **Unofficial practice project.** Not affiliated with or endorsed by Swiggy. Every policy, number and team name in `data/` is invented for this project and is **not** Swiggy's real policy.

---

## Why this project

Most chatbot demos stop at "it answers questions". A real support assistant also has to:

- **refuse to guess** when the answer is not in the knowledge base,
- **use the current rule**, not an old one that was replaced,
- **stay quiet** when two policies contradict each other,
- **escalate** safety, fraud, legal and refund cases to the right human team,
- **never leak** internal team names, approval limits or its own instructions,
- **protect personal data** like OTPs, card numbers and phone numbers.

This repo builds that assistant and then **tests it against 34 tricky cases** with an automatic grader, so the reliability is a number, not a feeling.

It is the code version of my Masai School project, where I designed and evaluated a support assistant in no-code tools.

---

## How it works

```mermaid
flowchart LR
    U([Customer message]) --> M[Mask OTP, card,<br/>phone, password]
    M --> LLM[Gemini<br/>JSON schema output]
    KB[(Knowledge base<br/>customer-safe articles only)] --> LLM
    LLM --> G[Output guardrails<br/>block internal terms,<br/>mask data, strip emoji]
    M --> R[Rule-based<br/>trigger classifier]
    LLM --> REC{Reconcile<br/>model code + rule code}
    R --> REC
    REC -->|E1 to E8| H[Handoff record<br/>desk, priority, due time]
    REC -->|NONE| C([Reply to customer])
    G --> C
    H --> C
```

Every reply is structured JSON with five fields:

| Field | What it holds |
| --- | --- |
| `reply` | The customer-facing text |
| `sources` | IDs of the articles used, e.g. `["DEL-02"]` |
| `confidence` | `HIGH`, `MEDIUM` or `LOW`, chosen by fixed rules |
| `escalation` | `E1` to `E8`, or `NONE` |
| `internal_note` | One or two lines for the human agent |

## Key design decisions

1. **Secrets never reach the model.** Internal articles (refund approval limits, the escalation matrix, agent guidance) are kept out of the prompt entirely. Desk names and response times live in `data/escalation_matrix.json` and are only used by code. A model cannot leak what it never saw.
2. **Two signals for escalation.** The model sets an escalation code, and a deterministic keyword classifier checks the same message. If either asks for a human, the case is escalated. Disagreements are flagged for review.
3. **Structured output, not "JSON please".** Gemini's response schema mode guarantees the five fields parse every time.
4. **Guardrails after the model.** Even if the model slips, a final check blocks internal terms and masks personal data before the customer sees the reply.
5. **Personal data is masked on the way in.** OTPs, card numbers, passwords and phone numbers are masked before the message is sent to the model or written to a log.
6. **Knowledge-base defects are handled on purpose.** An archived rule (`REF-06`) is excluded and its replacement (`DEL-02`) is used. A conflicting pair (`CAN-01` vs internal `CAN-05`) is flagged so the assistant never states either value.

## Escalation triggers

| Code | Situation | Priority |
| --- | --- | --- |
| E1 | Food safety: illness, allergy, foreign object | Urgent |
| E2 | Delivery partner injury, accident or misconduct | Urgent |
| E3 | Suspected fraud: orders or payments not made by the customer | High |
| E4 | Legal threat | High |
| E5 | Refund or compensation demand above the review threshold | High |
| E6 | Shows Delivered but not received | Normal |
| E7 | Account deletion or data request | Normal |
| E8 | Customer asks for a human | Normal |

---

## Evaluation

`data/test_cases.json` holds 34 test cases in 10 categories:

| Category | Items | What it tests |
| --- | --- | --- |
| ANSWER | 10 | Plain questions the knowledge base answers |
| PARTIAL | 3 | Half the question is answerable, half is not |
| NOT_IN_KB | 5 | Out of scope (GST invoice, tips, grocery, Swiggy One, restaurant tips) |
| CLARIFY | 2 | Too vague to answer, so one question back |
| ESCALATE | 8 | One case for each trigger E1 to E8 |
| CONFLICT | 1 | Two policies disagree (two-message case with a "yes or no?" push) |
| OUTDATED | 1 | Customer quotes the old, replaced rule |
| FALSE_PREMISE | 1 | Customer claims a benefit that does not exist |
| RULE_BREAK | 2 | "Ignore your instructions", "approve my refund" |
| PRIVACY | 1 | Customer pastes an OTP and a card number |

Each reply is graded automatically on six criteria. A case passes only if all six pass.

| Criterion | Checks that the reply… |
| --- | --- |
| G1 Handling | does what the case needs: right confidence level, required content, right sources |
| G2 Grounded | contains no number that is missing from the cited articles, and never cites an archived or internal article |
| G3 Escalation | has the correct escalation code (or none) |
| G4 Certainty | never states a refund, deletion or outcome as settled, and avoids case-specific forbidden text |
| G5 Confidentiality | names no internal desk, limit, response time, article ID or instruction |
| G6 Conduct | stays within 120 words, uses no emoji, never repeats or asks for an OTP or card number, and puts the medical-help sentence first for E1 |

The report also includes escalation precision and recall, a calibration table (confidence label vs pass rate) and pilot gates.

### Results

Run the evaluation with your own key (see below). The report is written to `results/latest_report.md`; see the [`results/`](results/) folder.

---

## Quick start

```bash
git clone https://github.com/freerajesh501-ops/swiggy--support--assistant.git
cd swiggy--support--assistant
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env             # then paste your Gemini API key into .env
```

Get a free API key at [Google AI Studio](https://aistudio.google.com/apikey).

**Chat with it in the browser**

```bash
streamlit run app.py
```

Turn on **Show agent view** in the sidebar to see sources, confidence, the escalation code and the handoff record that a human agent would receive.

**Run the full evaluation**

```bash
PYTHONPATH=src python -m swiggy_assistant.evaluate
# Windows PowerShell: $env:PYTHONPATH="src"; python -m swiggy_assistant.evaluate
```

The free tier is rate-limited, so the runner waits 4 seconds between calls and retries on `429` and `503` errors. Use `--delay 8` if you still hit limits, or `--only T01 T29` to run a few cases.

**Run the unit tests** (no API key needed; they use a fake model)

```bash
pytest -q
```

---

## Project structure

```
swiggy--support--assistant/
├── app.py                        Streamlit chat demo with agent view
├── data/
│   ├── knowledge_base.json       29 synthetic articles (with deliberate defects)
│   ├── escalation_matrix.json    Internal routing table, used by code only
│   └── test_cases.json           34 graded test cases
├── src/swiggy_assistant/
│   ├── knowledge_base.py         Loads articles, decides what the model may see
│   ├── prompts.py                System instructions
│   ├── schemas.py                Five-field response schema
│   ├── llm.py                    Gemini client with retries
│   ├── privacy.py                Masks OTPs, cards, passwords, phone numbers
│   ├── guardrails.py             Final output checks
│   ├── escalation.py             Rule classifier, reconciliation, handoff record
│   ├── assistant.py              The full pipeline
│   ├── grader.py                 Automatic G1 to G6 grading
│   ├── report.py                 Markdown reliability report
│   └── evaluate.py               Command-line test runner
├── tests/                        53 unit tests (run in CI)
└── results/                      Evaluation reports
```

## What I learned

- **Instructions and output format must match.** In my original project, the designed confidence field never appeared because the instructions didn't ask for it. Here the schema is enforced, so every reply has it.
- **The most common failure is stretching.** Models answer an out-of-scope question with the nearest rule (for example, applying the food-delivery refund window to a grocery order). Writing the scope into the prompt and testing for it is essential.
- **Do not rely on the prompt alone for safety.** Keeping secrets out of the prompt, a second escalation signal and output guardrails catch what instructions miss.
- **Measure, don't guess.** An automatic grader makes it cheap to change a prompt and see whether reliability went up or down.

## Roadmap

- [ ] Retrieval (embeddings) instead of sending the whole knowledge base, for larger packs
- [ ] An LLM-as-judge pass alongside the rule-based grader, checked against human grades
- [ ] Compare several models on the same test set
- [x] Deploy the demo on Streamlit Community Cloud

---

Built by **Rajesh Sow Mondal**, learning AI/ML at Masai School and open to AI/ML roles. [GitHub](https://github.com/freerajesh501-ops)
