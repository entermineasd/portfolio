# William Lee | AI & Software Development Portfolio

안녕하세요. Python 기반 업무 자동화, AI 서비스 프로토타입, 웹 애플리케이션 개발을 공부하고 만들고 있습니다.
I build AI-assisted workflow prototypes, document processing tools, and web applications. These are independently developed projects, not claims of commercial deployments or client engagements.

## Selected projects

| Project | Problem solved | Implementation | Status |
|---|---|---|---|
| [MeetingPro](https://github.com/entermineasd/meetingpro) | Turn meeting notes into accountable work | AI task extraction, role-based UI, completion dashboard, SQLite | Prototype |
| [AI Company](https://github.com/entermineasd/aicompany) | Compare competing proposals and coordinate analysis | Multi-role LLM orchestration, iterative debate, SSE streaming, history | Prototype |
| [Paper Summarizer](https://github.com/entermineasd/paper-summarizer) | Review academic documents faster | PDF text extraction, arXiv search, bilingual AI analysis | Prototype |
| [Document Summarizer](https://github.com/entermineasd/summarizer) | Extract essentials from lengthy text | Flask JSON endpoint, structured summary, actions and keywords | Prototype |
| [Expense Analyzer](https://github.com/entermineasd/portfolio) | Convert card messages to structured reports | User accounts, LLM extraction, category and monthly aggregation | Prototype |
| [Aron Knowledge Base — RAG](demos/rag-knowledge-base/README.md) | Search internal operational documents with cited answers | LangChain LCEL, native PostgreSQL/pgvector cosine retrieval, FastAPI, optional OpenAI/Ollama adapters | Technical demo: 20 tests passed (including actual pgvector), 10 sample cases passed; live model/PG18 not verified |
| [Custom Order Price Calculator](demos/custom-order.html) | Quote a configurable product instantly | Responsive HTML/CSS/JS, Unicode-aware character count, itemized pricing | Offline demo |

## What I can help build

- **AI workflow automation:** API integrations, structured output, document extraction, internal tools
- **Web prototypes:** Flask-based MVPs, dashboards, forms and interactive components
- **Python data processing:** CSV transformations, aggregation, validation and reproducible scripts
- **Technical documentation:** clear run instructions, architecture notes and test cases

## Review a working sample without API credentials

Download [the standalone Custom Order HTML](demos/custom-order.html) and open it in any modern browser. It runs locally and does not send orders or payments. Sample prices and options are fictional.

```bash
git clone https://github.com/entermineasd/portfolio.git
cd portfolio
node --test tests/custom-order.test.mjs
```

## Collaboration

I prefer small, well-defined deliverables with agreed acceptance criteria. AI tools are part of the development workflow; generated solutions still require human review and testing. Scope, timeline, budget, confidentiality, and payment terms are agreed before starting.

Additional private work is not published here; sanitized code samples can be discussed with permission.
