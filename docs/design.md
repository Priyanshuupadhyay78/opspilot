# OpsPilot Design Doc

## Problem
Ops teams spend hours each week on repetitive work: building reports,
checking campaign copy against rules, and following up with merchants
who have gone quiet. Headcount does not scale with this work.

## Candidate workflows (time per week is an estimate, to be validated)
| Workflow                          | Frequency | Est. time/week | Automate? |
|-----------------------------------|-----------|----------------|-----------|
| Weekly transaction report         | weekly    | 2 hrs          | Yes       |
| Campaign copy compliance review   | per campaign | 3 hrs       | Yes       |
| Inactive merchant follow-ups      | weekly    | 2 hrs          | Yes       |
| Monthly adoption tracking sheet   | monthly   | 1.5 hrs        | Later     |
| Meeting notes to CRM              | daily     | 30 min         | Later     |
| Onboarding document checks        | per merchant | 1 hr        | No (needs human judgment) |

## Chosen scope
Reports, campaign QC, and merchant follow-ups. They cover reporting,
compliance, and CRM work, and they exercise every JD requirement.

## Non-goals
- No message reaches a merchant without human approval.
- No real merchant data. Synthetic data only.
- No autonomous financial actions.

## Success metrics
- Report generation time: manual baseline vs. agent run
- QC precision and recall on a labelled test set
- Follow-up drafts approved without edits (%)
- Agent failure rate and cost per run