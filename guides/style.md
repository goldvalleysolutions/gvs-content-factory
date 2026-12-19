# Style Guide

_Owner: GVS · Marketing. Seeded for Content Factory v1 from the Gold Valley infographic and diagram style guidelines (updated November 15, 2026, with the December 4, 2026 color rules) plus Mike's standing site rules. Diagram layout detail lives in [diagrams.md](diagrams.md)._

## Standing Style Rules
- **Antique gold `#945D17`** is the color for links and for gold text on light backgrounds (white, the gold tint, slate 50, slate 100). **Hover is `#7A4C12`**, never lighter. **Body links are underlined**; nav and card links may go without an underline.
- **Brand gold `#EDAA4B` comes only from the design tokens.** It is for icons, buttons, rules, rings, fills, connectors, and text on dark backgrounds. It is **never text on white or light tints** (2.01:1 on white).
- **Graphic captions are in _italics_** (Mike, December 11, 2026).
- **No em dashes or en dashes** in visible copy, headings, titles, meta descriptions, alt text, social drafts or SVG text. Use commas, colons, periods or "to" for ranges.
- **Headings are Title Case.**
- **Meta descriptions are 120 to 155 characters.** Lead with the topic and the audience.
- **Page titles are at most 60 characters, including the site suffix.**
- **Demo data only in screenshots.** Never real client, customer or personal data. Mark sample data with a small "Example" chip if needed.
- **Qualitative results only.** No fabricated metrics, percentages, ROI figures or invented numbers.
- **No pricing or contact details in blog posts or graphics.**

## Palette

| Token | Hex | Used for |
|---|---|---|
| Brand gold | `#EDAA4B` | The person's step (fill and border), step-number rings, the short gold rule under a title, icons on white, connectors. Never text on white. |
| Antique gold | `#945D17` | Links, gold text on light backgrounds, gold labels, kickers and the Example chip in graphics |
| Antique gold hover | `#7A4C12` | Link hover |
| Ink | `#0F172A` | Titles and text on gold |
| Slate | `#475569` | Sub text and legend text |
| Borders | `#CBD5E1` / `#E2E8F0` | Box and card borders, dividers |
| Gold tint | `#EDAA4B1A` | The person's lane, icon tiles, gold chip fill |
| Green | `#059669` / `#ECFDF5` | Safe (read only, sends nothing). Never decoration. |
| Red | `#DC2626` / `#FEF2F2` | Risk. Never decoration. |

## Graphics in Articles
- **Family A, airy docs:** light background, plenty of room, no dark-slate diagram chrome. Type is Inter with a `sans-serif` fallback.
- **The person is always "You",** never a name.
- One idea per graphic, one direction of flow, a handful of boxes. A reader should get it in about ten seconds.
- **Text in a graphic must not render larger than the article body text** (16px on Thoughts posts). Measure at 1280 and 390 CSS px widths. Prefer HTML/CSS or inline SVG sized so type stays at or under 16px.
- Step boxes: 12px radius, 2px border, no shadow. Cards may use the site's light shadow. Chips and pills are fully rounded.
- Bootstrap Icons, one per box, color following the box kind.
- **Whenever Mike says he does not like something in a graphic, it becomes a dated rule** in this guide (or in [diagrams.md](diagrams.md)) and applies going forward.

## Connectors and Arrows (November 15 and 16, 2026)
- Gold hairline in brand gold `#EDAA4B`: 1.25px in articles and documents, 2px on slides.
- Horizontal and vertical segments only, with slightly rounded corners of about 3px. No diagonal or curved connectors.
- Small closed, filled triangle heads in real pixels: about 6 x 7px in articles, 8 x 9px on slides (`markerUnits="userSpaceOnUse"`). Arrowheads only, no dots.
- Anchors at the midpoint of box edges, about a 4px gap between the arrow tip and the border. Branches use a shared trunk.
- Labels such as "Yes" or "No" sit on a white pill.
- Line crossings: see the December 13 rule in [diagrams.md](diagrams.md).

## Screenshots
- Demo accounts and demo data only.
- Put an italic caption under each screenshot.
- Ad-hoc how-tos include a shot list beside the draft (see [voice.md](voice.md), section 1d).

## Accessibility
- Write alt text as the path in plain sentences, plus the takeaway. No dashes.
- Color is never the only signal.
