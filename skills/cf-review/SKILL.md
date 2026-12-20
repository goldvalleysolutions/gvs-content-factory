---
name: cf-review
description: >-
  Use to review a Content Factory draft in one consolidated pass across four
  lenses, grade each lens A to F with a B floor, and triage findings into
  Must-Fix, Optional and dropped nitpicks.
---
# cf-review

Step 3 of 4: `cf-brief` > `cf-draft` > `cf-review` > `cf-package`. One skill, one pass. It replaces the heavy multi-agent prospect panel for routine runs.

## Inputs
- The draft package in `runs/<slug>/`.
- The content spec `runs/<slug>/brief.md`.
- All guides in `guides/`.
- The rework count so far (0 on the first review).

## Pass 1: Four Lenses, One Pass
Review the draft, diagrams and social drafts against the spec and the guides, one lens at a time, and record findings with a location:

1. **Voice & Clarity** against [voice](../../guides/voice.md), including Mike's Red Pens. Does it sound like Mike, read clearly, lead with the reader's outcome, and stay calm and concrete?
2. **Reader and Audience Value.** Would a small business owner or operations manager find real use in it? Concrete takeaways, no fluff, no padding, and a useful ending.
   - **Plain language, no jargon (Mike, December 19, 2026).** Avoid technical and business jargon in Gold Valley articles unless it is unavoidable (such as AI or MCP). Explain things in plain language that everyday readers connect with. The "SMB" acronym is never used; write "small businesses" or "small and mid-sized businesses" instead. Flag jargon and any "SMB" under this lens.
3. **Accuracy & Rule Compliance** against [brand](../../guides/brand.md) and [style](../../guides/style.md), and the acceptance criteria in the spec. Check facts, UI names, claims, forbidden terms, dashes, headings, title and meta lengths, and invented numbers.
4. **Visuals & Style** against [diagrams](../../guides/diagrams.md) and [style](../../guides/style.md). Look at the rendered screenshots: spacing, overlaps, line intersections, Yes/No branches, label size, gold text color, italic captions, alt text.

Run `python3 scripts/lint-content.py runs/<slug>`. Every lint error is a finding for lens 3 or 4.

## Grading (A to F)
Grade each lens, then give an overall grade equal to the lowest lens grade.

| Grade | Meaning |
|---|---|
| A | Meets the guides and the spec; publishable as is. |
| B | Solid; only Optional notes remain. |
| C | At least one Must-Fix issue that weakens the piece or breaks a rule. |
| D | Several Must-Fix issues, or a lens goal largely missed. |
| F | Off brief, off voice, or a hard brand rule broken. |

**B floor: any lens or the overall grade below B goes back for rework.**

## Pass 2: Arbiter Triage
Go through every finding and sort it:
- **Must-Fix (blocking):** breaks a guide rule or an acceptance criterion, is factually wrong, misleads the reader, or leaves a diagram overlapping, unreadable or off convention.
- **Optional:** a real improvement that doesn't block approval.
- **Dropped nitpicks:** taste, preference not backed by a guide, or speculation with no realistic impact. **Drop them explicitly** and list them with a one-line reason, so drafts don't churn on taste. Be careful before dropping a brand, style or diagram rule finding: a rule in a guide is never a nitpick.

## Rework Loop
- If the verdict is **Rework**, send only the Must-Fix list back to `cf-draft`, then review again.
- **Hard cap: 2 rework cycles.** If the draft is still below B after the second rework (the third review), stop and escalate to Mike with the scorecard and the open Must-Fix items.

## Output
A scorecard from [templates/review-scorecard.md](../../templates/review-scorecard.md) saved as `runs/<slug>/review-scorecard.md`, with the four lens grades, overall grade, B-floor verdict (Pass, Rework or Escalate), Must-Fix, Optional, Dropped Nitpicks, and the rework count. Validate it with `python3 scripts/lint-content.py runs/<slug>/review-scorecard.md`.
