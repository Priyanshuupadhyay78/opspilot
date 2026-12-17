# OpsPilot

An AI operations platform for merchant teams. Three AI agents handle recurring internal work: weekly reporting, campaign compliance checks, and merchant follow-ups. A human approves anything that reaches a merchant.

## Status

- [x] Week 1: Project setup, design doc, database schema, synthetic data
- [ ] Week 2: Report Agent
- [ ] Week 3: Follow-up Agent (tool calling)
- [ ] Week 4: Approval queue and dashboard
- [ ] Week 5: Campaign QC Agent (RAG)
- [ ] Week 6: n8n workflows, Docker, deployment
- [ ] Week 7: Evals, tests, CI
- [ ] Week 8: Docs and demo

## Setup

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m app.db.seed
```

## Documentation

- [Design doc](docs/design.md): problem, workflow selection, scope, success metrics

## Tech

Python, SQLAlchemy, pandas, Faker (synthetic data). More added weekly.