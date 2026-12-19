# Diagram Guide

_Owner: GVS · Marketing. Seeded for Content Factory v1 from the November 1, 2026 GVS diagram style guide, the infographic style guidelines, and Mike's December 13, 2026 diagram rules. The renderer is [`tools/gvsdiagram.py`](../tools/gvsdiagram.py)._

One job per diagram: show who does what, in what order, and where a person stays in charge. A reader should get it in about 10 seconds.

## Mike's December 13, 2026 Rules (Standing)
1. **Generous spacing, zero overlaps.** Always give enough space between all diagram items (labels, arrows, lines, boxes and card borders), with nothing touching or crowding. **Screenshot verification is mandatory:** render every diagram, look at the screenshot at display size and in zoomed crops of gutters and labels, and fix any overlap before handoff.
2. **Line intersections:** when two lines intersect and do **not** interact, the line on top hops (bridges) over the other. When the lines **do** interact (they join or share a flow), they cross straight through. Prefer layouts with no crossings at all.
3. **Standard flowchart conventions.** Use the common shapes: rounded terminal for start and end, rectangle for a process step, diamond for a decision, parallelogram for input or output. A decision diamond sends its **Yes** and **No** paths out of its **left and right sides**, each with an explicit `Yes` or `No` label, and the branch turns down to the next step. A repeat (do/while) loops back along the side with a labeled arrow. Flow diagrams are welcome in the Automations series, especially for if/then and do/while steps.
4. Put a loop label outside its loop line, on the side away from the boxes, and keep label text well inside its shape, including slanted diamond and parallelogram edges.

## Article Diagram Rules
- **Diagrams are capped at 1:1.** An article diagram never displays wider than its own canvas width: wrap it as `md:max-w-[<vbw>px] mx-auto`, where `<vbw>` is the SVG viewBox width.
- **Labels are at most 16px** as displayed, never larger than the article body text. Measure at 1280 and 390 CSS px.
- **Antique gold `#945D17`** for gold text on light backgrounds in new diagrams (labels, kickers, the Example chip). Brand gold `#EDAA4B` is never text on light backgrounds.
- One idea per diagram, one direction of flow (left to right or top to bottom), few boxes (aim for 3 to 6), readable on a phone at 390 px. No spiderweb or "AI-looking" diagrams. One diagram per idea, not two versions of it.
- Captions under diagrams are in italics.

## Palette and Type
Use the palette in [style.md](style.md). Light background only. Gold marks **you, the person**. Green and red carry meaning (safe, risk), never decoration. Type is Inter.

| Step kind | Fill | Border |
|---|---|---|
| Your step | `#EDAA4B` | `#EDAA4B`, with the dark "You" pill |
| AI step | white | `#CBD5E1` |
| Safe step | `#ECFDF5` | `#059669` |
| Risk step | `#FEF2F2` | `#DC2626` |
| Scheduled trigger | `#EDAA4B1A` | `#EDAA4B` dashed |

- The person is always **You**, never a name.
- Step boxes have no shadow; shadows belong to cards only.
- Any illustration with sample data carries the gold **Example** chip (text `#945D17`). Never show real client data.
- No em or en dashes in diagram text.

## Connectors
Gold hairline `#EDAA4B` (1.25px in articles, 2px on slides), orthogonal with about 3px rounded corners, small closed triangle heads, midpoint anchors, about a 4px tip gap, shared trunk for branches, no dots. Dashed means optional or a loop. Branch labels such as "Yes" and "No" sit on white pills. See [style.md](style.md).

## Swimlanes and Decisions
- Process diagrams may use decision diamonds, branching from the sides with Yes/No labels (December 13 rule above).
- Swimlanes show who does each step, for example You, Gold Valley and the bot. Your lane is first and filled with the gold tint. Thin grey dividers; lane labels at or below 16px. Two or three lanes; four at most.

## Legends
A row under the diagram listing only what the diagram uses: Your step with the You pill, AI step, Safe, Risk, Scheduled trigger, Rework loop, Paid plans only.

## Accessibility
Alt text for every diagram, written as the numbered path in plain sentences: lanes first, then each step in order, then the one-line takeaway. Say "You", match the post's wording, no dashes.

## Using `tools/gvsdiagram.py`
Renders `flow`, `swimlane`, `ladder` and `grid` diagrams from a JSON spec to PNG. Standard library Python plus a headless Chromium (Playwright's headless shell, Chrome or Chromium; or set `CHROME_BIN`).

```bash
python3 tools/gvsdiagram.py specs/my-diagram.json -o out/my-diagram.png --article-display 720
```

- `--article-display 720` caps every font so it shows at or below 16px at that display width. Use it for article diagrams.
- `--html out.html` keeps the page for inspection.
- The tool prints a `WARNING` and exits 2 if text overflows a box.
- Icons: Bootstrap Icons SVGs in `tools/icons/`.
- Optional: set `GVS_DIAGRAM_DECK` to a local copy of the training deck folder to use its CSS, and `GVS_DIAGRAM_FONT` to an Inter font file.
- Spec fields: `type`, `width` (1080 blog, 1200 web, 1600 slide), `kicker`, `title` (wrap one phrase in `[[ ]]` for the gold highlight, rendered in Antique gold), `subtitle`, `note`, `legend`, `lanes`, `steps`, `edges`, and spacing (`box_h`, `gap`, `gap_after`, `col_gap`).
- The renderer does not draw decision diamonds or line hops. Build those diagrams as inline SVG that follows this guide, and verify them the same way.

## Checklist Before Handoff
- [ ] One idea, one direction of flow, few boxes.
- [ ] Generous spacing, zero overlaps or crowding, confirmed on a screenshot at display size and in zoomed crops.
- [ ] Intersecting lines hop when they don't interact and cross straight through when they do.
- [ ] Decision diamonds branch out the sides with explicit Yes/No labels.
- [ ] Labels at most 16px; diagram capped at 1:1.
- [ ] Gold text on light backgrounds is `#945D17`; no `#EDAA4B` text on light backgrounds.
- [ ] No names, no real client data, no invented numbers, no em or en dashes.
- [ ] Alt text written; italic caption under the diagram.
