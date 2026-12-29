# AI Expense Analyzer | 카드 문자 지출 분석기

**Structured expense tracking from unstructured Korean card notifications.**
카드 승인 문자를 입력하면 AI가 가맹점·금액·날짜·카테고리를 추출하고 개인별 지출 내역을 집계하는 Flask 웹 앱입니다.

## Selected work

**[View the complete project portfolio / 전체 프로젝트 보기](PROJECTS.md)** · **[Custom Order interactive demo](demos/custom-order.html)**

## Implemented features

- Account registration, sign-in and per-user expense storage
- Korean card notification parsing with OpenAI structured JSON output
- Month/category aggregation and expense report dashboard
- Separate Python script for experimenting with AI parsing and CSV export

## Data flow

```mermaid
flowchart LR
  A[Card notification text] --> B[Flask]
  B --> C[LLM extraction]
  C --> D[SQLite]
  D --> E[Expense report]
```

## Stack

Python · Flask · SQLite · Flask-SQLAlchemy · OpenAI API · HTML/CSS/JavaScript

## Local setup / 로컬 실행

Requires Python 3 and your own OpenAI API key. API usage may incur charges.

```bash
git clone https://github.com/entermineasd/portfolio.git
cd portfolio
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
export OPENAI_API_KEY="your-api-key"
python final_app.py
```

Open the local URL printed by Flask. On a default configuration, use http://127.0.0.1:5000.

## Source layout

| File | Purpose |
|---|---|
| `final_app.py` | Flask application, account flows and report UI |
| `test_ai.py` | API-backed parsing experiment (not an offline unit test; may incur API charges) |
| `demos/custom-order.html` | Standalone frontend prototype, no API key required |
| `tests/custom-order.test.mjs` | Offline unit checks for price calculations |
| `PROJECTS.md` | Project case-study index |

Run the frontend calculation checks with Node.js: `node --test tests/custom-order.test.mjs`.

## Scope / 운영 범위

This is an independently developed prototype, not an audited production deployment. Use synthetic inputs for evaluation; do not submit real customer data or confidential documents to external AI services without permission. Model output can be inaccurate. Production use requires authorization, input validation, rate limits and security review.

Use a fresh local database for any evaluation. Review authentication and session security before public deployment.
