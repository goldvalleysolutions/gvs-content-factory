# Gold Valley Solutions Content Factory

The Content Factory turns a Marketing brief into finished writing, diagrams and social drafts that sound like Gold Valley Solutions and follow its brand rules. Version 1 keeps it lightweight: four modular guides, a four-skill pipeline, four templates, and a standard-library lint.

## Who Does What

| Role | Responsibility |
|---|---|
| **GVS · Marketing** | Owns brand, voice and positioning, and supplies the content brief. |
| **Dev · Content Factory** | Runs the four-skill pipeline and produces the finished package. |
| **Dev · Software Factory** | Publishes approved content to the website (`www`), on `test` first. Nothing goes to `main` without Mike's explicit OK. |
| **Mike** | Approves finished packages, and is the only one who promotes to `main`. |

## Layout

```
guides/       voice.md, brand.md, style.md, diagrams.md (one module each)
skills/       cf-brief, cf-draft, cf-review, cf-package (each skills/<name>/SKILL.md)
templates/    brief.md, article.md, review-scorecard.md, review-page.html
LICENSE       MIT License for this repository
tools/        gvsdiagram.py and icons/ (diagram renderer; icons/LICENSE has the Bootstrap Icons notice)
scripts/      lint-content.py, verify-local.sh
tests/        test_lint_content.py
.github/      ci.yml, dependabot.yml
```

## Pipeline

1. **[cf-brief](skills/cf-brief/SKILL.md):** normalize and validate a Marketing brief into a compact content spec.
2. **[cf-draft](skills/cf-draft/SKILL.md):** draft the copy, diagram specs and assets, and matching social drafts against the guides.
3. **[cf-review](skills/cf-review/SKILL.md):** one consolidated review with four lenses (Voice & Clarity, Reader and Audience Value, Accuracy & Rule Compliance, Visuals & Style), A to F grades with a B floor, and Arbiter triage into Must-Fix, Optional and dropped nitpicks. At most 2 rework cycles before escalating to Mike.
4. **[cf-package](skills/cf-package/SKILL.md):** assemble the handoff bundle and summary for Mike's approval and the website PR handoff.

Each skill is a standard `SKILL.md` with front matter, so it loads directly as an agent skill.

## Guides Are Modular
Each guide stands alone. To reevaluate or swap one (for example Voice), edit or replace that file in `guides/` only. The skills always read the current files in `guides/`, so no skill changes are needed.

- [guides/voice.md](guides/voice.md): Mike's voice, standing voice rules, and the **Mike's Red Pens** log of his corrections.
- [guides/brand.md](guides/brand.md): naming, product line, and standing brand rules.
- [guides/style.md](guides/style.md): colors, captions, dashes, headings, titles, meta descriptions, screenshots.
- [guides/diagrams.md](guides/diagrams.md): diagram layout, flowchart and spacing rules, and how to use the renderer.

When Mike corrects a draft, add a dated row to Mike's Red Pens (or a dated rule to the style or diagram guide for graphics).

## Checks

```bash
scripts/verify-local.sh
```

This compiles the Python tools, runs the lint on the repository, and runs the unit tests. It needs only Python 3 and bash.

```bash
python3 scripts/lint-content.py [paths...]
```

The lint checks Markdown, SVG and HTML for:
- forbidden terms (including the "SMB" acronym in drafts and articles) and internal paths,
- brand gold `#EDAA4B` used as text on light backgrounds,
- em and en dashes,
- the review scorecard fields and B-floor verdict,
- broken internal Markdown links.

Guides, skills, templates, the README, scripts and tests state the rules, so they may name forbidden terms and dash characters. Internal paths are checked in every file. Drafts, articles, social copy, diagrams and packages are checked strictly. CI runs `scripts/verify-local.sh` on pull requests and on pushes to `test` and `main`.

## Review Page
[templates/review-page.html](templates/review-page.html) is a reusable, self-contained HTML page for showing a finished piece to Mike. It has slots for the article copy, diagrams, the review scorecard and the social drafts. Links and gold text use Antique gold `#945D17`; brand gold `#EDAA4B` is only a decorative accent.

## License
This repository is released under the [MIT License](LICENSE), copyright 2026 Gold Valley Solutions. The bundled Bootstrap Icons SVGs in `tools/icons/` are MIT licensed by The Bootstrap Authors; see [tools/icons/LICENSE](tools/icons/LICENSE).

## Branches
Work lands on `test` through pull requests. `main` holds only what Mike has approved.
