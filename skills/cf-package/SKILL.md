---
name: cf-package
description: >-
  Use after cf-review passes to assemble the final handoff bundle: final copy,
  diagram assets, review scorecard, optional HTML review page, and a concise summary for Mike's approval
  and the www PR handoff.
---
# cf-package

Step 4 of 4: `cf-brief` > `cf-draft` > `cf-review` > `cf-package`.

## Preconditions
- The latest scorecard verdict is **Pass** (every lens and the overall grade at B or better). If it is Rework or Escalate, don't package; return to the loop or to Mike.

## Steps
1. Create `runs/<slug>/package/` with:
   - `article.md`: the final copy, with front matter (title, meta description, pillar, series).
   - `diagrams/`: final diagram assets (SVG or PNG), specs and alt text.
   - `social.md`: final social drafts.
   - `review-scorecard.md`: the passing scorecard.
   - `summary.md`: the handoff summary (below).
   - `review-page.html`: optional, a copy of [templates/review-page.html](../../templates/review-page.html) with its slots filled: article copy, diagrams, scorecard and social drafts. Use it when Mike wants one page to review the whole package.
2. Run `python3 scripts/lint-content.py runs/<slug>/package` and fix any finding before handing off.
3. Write `summary.md` in a few short lines:
   - Title, pillar, audience, word count.
   - Final grades per lens and overall, rework cycles used.
   - Diagrams included, and confirmation that screenshots were checked.
   - Open Optional notes Mike may want to consider.
   - Anything Mike needs to decide.
4. Hand off:
   - **Mike approves** the package. Nothing publishes without his approval.
   - After approval, the website PR goes to **Dev · Software Factory**, which opens it against `test` on the `www` repo. It never goes to `main` without Mike's explicit OK.

## Output
The package folder and a short note to Mike with the summary.
