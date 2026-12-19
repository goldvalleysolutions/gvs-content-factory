---
name: cf-brief
description: >-
  Use when a Marketing content brief arrives, to normalize and validate it into a
  compact content spec (audience, blog pillar, thesis, target length, diagrams,
  channels, acceptance criteria) before drafting.
---
# cf-brief

Step 1 of 4 in the Content Factory pipeline: `cf-brief` > `cf-draft` > `cf-review` > `cf-package`. Run by Dev · Content Factory. Briefs come from GVS · Marketing, which owns brand, voice and positioning.

## Inputs
- The Marketing brief (any format).
- The guides: [voice](../../guides/voice.md), [brand](../../guides/brand.md), [style](../../guides/style.md), [diagrams](../../guides/diagrams.md).

## Steps
1. Read the brief and the four guides.
2. Fill in [templates/brief.md](../../templates/brief.md). Keep it compact: one line per field where possible.
3. Normalize:
   - **Audience:** one of the three audiences in the voice guide (curious owner, operations manager, idea-rich non-technical person), or the audience the brief names.
   - **Blog pillar:** one of Interesting developments for small businesses, Current active series, Product announcements. Note the series or track if any.
   - **Thesis:** one sentence saying what the reader takes away.
   - **Target length:** default 600 to 800 words for a blog post.
   - **Diagrams needed:** count and the one idea each shows, or "none".
   - **Channels:** website article, LinkedIn, other social.
   - **Acceptance criteria:** testable checks, including the standing rules from the guides.
4. Validate. Flag, don't guess, when:
   - the thesis, audience or pillar is missing or ambiguous;
   - the brief asks for something a guide forbids (pricing or contact details in a post, metrics, client stories, the "Professor" title, the personal X handle, private LetBob data);
   - the target length conflicts with the voice guide.
   Send open questions back to GVS · Marketing in one short list.
5. Save the spec as `runs/<slug>/brief.md` in the working folder for this piece.

## Output
A completed content spec that `cf-draft` can follow without rereading the original brief, plus any open questions for Marketing.
