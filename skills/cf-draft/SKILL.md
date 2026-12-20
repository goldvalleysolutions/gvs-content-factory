---
name: cf-draft
description: >-
  Use after cf-brief to draft the copy, diagram specs and assets, and matching
  social drafts for a content piece, strictly against the modular guides.
---
# cf-draft

Step 2 of 4: `cf-brief` > `cf-draft` > `cf-review` > `cf-package`.

## Inputs
- The content spec from `cf-brief` (`runs/<slug>/brief.md`).
- All guides in `guides/`. Always read the current files; never rely on memory of them. Mike's Red Pens in [voice](../../guides/voice.md) override older rules.

## Steps
1. **Outline** against the spec: the template for the track (for ad-hoc articles, situation, problem, fix in concrete steps, screenshots, checklist), plain Title Case headings, and no closing contact section (site-wide calls to action live in the website template, not in the article body).
2. **Draft the copy** in [templates/article.md](../../templates/article.md):
   - Follow [voice](../../guides/voice.md): lead with the reader's outcome, alongside not just for, calm and measured, flowing sentences, substance over fluff.
   - Follow [brand](../../guides/brand.md): no "Professor", no personal X handle, no private LetBob data, no "Mike" in visible website copy, first person.
   - Follow [style](../../guides/style.md): no em or en dashes, Title Case headings, meta description 120 to 155 characters, title at most 60 characters including the suffix, italic captions, qualitative results only, demo data only.
3. **Diagrams:** for each diagram in the spec, write a short diagram spec (the one idea, steps, who acts), then build it with [`tools/gvsdiagram.py`](../../tools/gvsdiagram.py) or as inline SVG following [diagrams](../../guides/diagrams.md). Render it, take a screenshot, and check spacing, overlaps, line intersections and Yes/No branches on diamonds. Write alt text.
4. **Social drafts:** write matching drafts for each channel in the spec (for example a LinkedIn post), in the same voice and under the same rules. Keep them short and point to the article.
5. **Self-check:** run `python3 scripts/lint-content.py runs/<slug>` and fix every finding. Walk the checklist in voice guide section 6.
6. Save to `runs/<slug>/`: `article.md`, diagram specs and assets, `social.md`, and a shot list if screenshots are planned.

## Output
A complete draft package ready for `cf-review`, with the lint clean.
