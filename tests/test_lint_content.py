"""Unit tests for scripts/lint-content.py: pass and fail cases for every rule, plus the repository itself."""
import importlib.util
import pathlib
import subprocess
import sys
import tempfile
import unittest

ROOT = pathlib.Path(__file__).resolve().parent.parent
LINT = ROOT / "scripts" / "lint-content.py"
spec = importlib.util.spec_from_file_location("lint_content", LINT)
lint = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lint)

PROFESSOR = "Prof" + "essor"
PERSONAL_X = "@mike" + "cbowers"
INTERNAL = "/" + "workspace/"
EM, EN = "\u2014", "\u2013"

GOOD_SCORECARD = """# Review Scorecard: Example

- **Piece:** example
- **Review round:** 1
- **Rework count:** 0

## Lens Grades

| Lens | Grade (A to F) | Notes |
|---|---|---|
| Voice & Clarity | A | |
| Reader and Audience Value | B | |
| Accuracy & Rule Compliance | A | |
| Visuals & Style | B | |

- **Overall grade:** B

## B-Floor Verdict
- **Verdict:** Pass

## Must-Fix
- none

## Optional
- Tighten the closing line.

## Dropped Nitpicks
- Prefers "also" over "and": taste, not backed by a guide.
"""


class LintCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = pathlib.Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        p = self.dir / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        return p

    def rules(self, path, strict=False):
        return [f.rule for f in lint.lint_file(path, self.dir, strict)]

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(LINT), *map(str, args)], capture_output=True, text=True)


class TestForbiddenTerms(LintCase):
    def test_professor_fails_in_draft(self):
        p = self.write("runs/x/article.md", f"Ask the {PROFESSOR} about it.\n")
        self.assertIn("forbidden-term", self.rules(p))

    def test_professor_case_insensitive(self):
        p = self.write("runs/x/article.md", f"the {PROFESSOR.lower()} said\n")
        self.assertIn("forbidden-term", self.rules(p))

    def test_personal_handle_fails_in_draft(self):
        p = self.write("runs/x/social.md", f"Follow {PERSONAL_X} for more.\n")
        self.assertIn("forbidden-term", self.rules(p))

    def test_internal_path_fails_in_draft(self):
        p = self.write("runs/x/article.md", f"See {INTERNAL}orgs/notes.md\n")
        self.assertIn("forbidden-term", self.rules(p))

    def test_internal_path_fails_even_in_guides(self):
        p = self.write("guides/voice.md", f"Source: {INTERNAL}notes.md\n")
        self.assertIn("forbidden-term", self.rules(p))

    def test_clean_draft_passes(self):
        p = self.write("runs/x/article.md", "A plain, useful paragraph for owners.\n")
        self.assertEqual(self.rules(p), [])

    def test_rule_definitions_may_name_rules(self):
        p = self.write("guides/brand.md", f'Never use the "{PROFESSOR}" title. Keep {PERSONAL_X} separate.\n')
        self.assertEqual(self.rules(p), [])

    def test_strict_enforces_rule_definitions(self):
        p = self.write("guides/brand.md", f'Never use the "{PROFESSOR}" title.\n')
        self.assertIn("forbidden-term", self.rules(p, strict=True))


class TestDashes(LintCase):
    def test_em_dash_fails(self):
        p = self.write("runs/x/article.md", f"It works {EM} most days.\n")
        self.assertIn("dash", self.rules(p))

    def test_en_dash_fails(self):
        p = self.write("runs/x/article.md", f"600{EN}800 words\n")
        self.assertIn("dash", self.rules(p))

    def test_dash_in_svg_fails(self):
        p = self.write("runs/x/diagram.svg", f'<svg><text x="1" y="1">Start {EM} end</text></svg>\n')
        self.assertIn("dash", self.rules(p))

    def test_hyphen_passes(self):
        p = self.write("runs/x/article.md", "A well-formed, step-by-step guide, 600 to 800 words.\n")
        self.assertEqual(self.rules(p), [])

    def test_guide_documenting_dashes_is_exempt(self):
        p = self.write("guides/style.md", f"No em dashes ({EM}) or en dashes ({EN}).\n")
        self.assertEqual(self.rules(p), [])


class TestGoldText(LintCase):
    def test_svg_text_brand_gold_on_light_fails(self):
        p = self.write("runs/x/d.svg", '<svg viewBox="0 0 100 50"><rect width="100" height="50" fill="#fff"/>'
                                       '<text x="5" y="20" fill="#EDAA4B">Gold</text></svg>')
        self.assertIn("gold-text", self.rules(p))

    def test_svg_tspan_and_inherited_fill_fail(self):
        p = self.write("runs/x/d.svg", '<svg viewBox="0 0 100 50"><g fill="#EDAA4B"><text x="5" y="20">A</text></g>'
                                       '<text x="5" y="40"><tspan fill="#edaa4b">B</tspan></text></svg>')
        self.assertEqual(self.rules(p).count("gold-text"), 2)

    def test_svg_antique_gold_passes(self):
        p = self.write("runs/x/d.svg", '<svg viewBox="0 0 100 50"><text x="5" y="20" fill="#945D17">Gold</text></svg>')
        self.assertEqual(self.rules(p), [])

    def test_brand_gold_shapes_and_strokes_pass(self):
        p = self.write("runs/x/d.svg", '<svg viewBox="0 0 100 50"><rect width="40" height="20" fill="#EDAA4B"/>'
                                       '<path d="M0 0 L10 10" stroke="#EDAA4B" fill="none"/></svg>')
        self.assertEqual(self.rules(p), [])

    def test_brand_gold_text_on_dark_passes(self):
        p = self.write("runs/x/d.svg", '<svg viewBox="0 0 200 50"><rect width="200" height="50" fill="#FFFFFF"/>'
                                       '<rect x="100" y="0" width="100" height="50" fill="#0F172A"/>'
                                       '<text x="110" y="30" fill="#EDAA4B">On dark</text></svg>')
        self.assertEqual(self.rules(p), [])

    def test_html_inline_color_fails(self):
        p = self.write("runs/x/page.html", '<p style="color:#EDAA4B">Link</p>')
        self.assertIn("gold-text", self.rules(p))

    def test_html_color_on_dark_parent_passes(self):
        p = self.write("runs/x/page.html", '<div style="background:#0F172A"><span style="color:#EDAA4B">Ok</span></div>')
        self.assertEqual(self.rules(p), [])

    def test_css_class_color_fails(self):
        p = self.write("runs/x/site.css", ".kicker { color: #EDAA4B; }\n")
        self.assertIn("gold-text", self.rules(p))

    def test_css_class_color_on_dark_passes(self):
        p = self.write("runs/x/site.css", ".footer { background: #0F172A; color: #EDAA4B; }\n")
        self.assertEqual(self.rules(p), [])

    def test_markdown_with_inline_html_fails(self):
        p = self.write("runs/x/article.md", '<span style="color:#EDAA4B">Gold</span>\n')
        self.assertIn("gold-text", self.rules(p))


class TestScorecard(LintCase):
    def test_good_scorecard_passes(self):
        p = self.write("runs/x/review-scorecard.md", GOOD_SCORECARD)
        self.assertEqual(self.rules(p), [])

    def test_missing_lens_fails(self):
        p = self.write("runs/x/review-scorecard.md", GOOD_SCORECARD.replace("| Visuals & Style | B | |\n", ""))
        self.assertIn("scorecard", self.rules(p))

    def test_missing_sections_fail(self):
        for section in ("## Must-Fix", "## Optional", "## Dropped Nitpicks"):
            p = self.write("runs/x/review-scorecard.md", GOOD_SCORECARD.replace(section, "## Other"))
            self.assertIn("scorecard", self.rules(p), section)

    def test_missing_overall_or_verdict_fails(self):
        p = self.write("runs/x/review-scorecard.md", GOOD_SCORECARD.replace("- **Overall grade:** B\n", ""))
        self.assertIn("scorecard", self.rules(p))
        p = self.write("runs/x/review-scorecard.md", GOOD_SCORECARD.replace("- **Verdict:** Pass\n", ""))
        self.assertIn("scorecard", self.rules(p))

    def test_invalid_grade_fails(self):
        p = self.write("runs/x/review-scorecard.md", GOOD_SCORECARD.replace("| Voice & Clarity | A |", "| Voice & Clarity | Z |"))
        self.assertIn("scorecard", self.rules(p))

    def test_b_floor_pass_below_b_fails(self):
        p = self.write("runs/x/review-scorecard.md", GOOD_SCORECARD.replace("| Visuals & Style | B |", "| Visuals & Style | C |")
                       .replace("- **Overall grade:** B", "- **Overall grade:** C"))
        msgs = [f.message for f in lint.lint_file(p, self.dir)]
        self.assertTrue(any("B floor" in m for m in msgs), msgs)

    def test_rework_below_b_passes_check(self):
        p = self.write("runs/x/review-scorecard.md", GOOD_SCORECARD.replace("| Visuals & Style | B |", "| Visuals & Style | C |")
                       .replace("- **Overall grade:** B", "- **Overall grade:** C").replace("**Verdict:** Pass", "**Verdict:** Rework"))
        self.assertEqual(self.rules(p), [])

    def test_overall_above_lowest_lens_fails(self):
        p = self.write("runs/x/review-scorecard.md", GOOD_SCORECARD.replace("- **Overall grade:** B", "- **Overall grade:** A"))
        self.assertIn("scorecard", self.rules(p))

    def test_rework_after_cap_must_escalate(self):
        p = self.write("runs/x/review-scorecard.md", GOOD_SCORECARD.replace("| Visuals & Style | B |", "| Visuals & Style | C |")
                       .replace("- **Overall grade:** B", "- **Overall grade:** C").replace("**Verdict:** Pass", "**Verdict:** Rework")
                       .replace("**Rework count:** 0", "**Rework count:** 2"))
        msgs = [f.message for f in lint.lint_file(p, self.dir)]
        self.assertTrue(any("Escalate" in m for m in msgs), msgs)

    def test_escalate_after_cap_passes(self):
        p = self.write("runs/x/review-scorecard.md", GOOD_SCORECARD.replace("| Visuals & Style | B |", "| Visuals & Style | D |")
                       .replace("- **Overall grade:** B", "- **Overall grade:** D").replace("**Verdict:** Pass", "**Verdict:** Escalate")
                       .replace("**Rework count:** 0", "**Rework count:** 2"))
        self.assertEqual(self.rules(p), [])

    def test_template_has_required_fields(self):
        self.assertEqual([f.rule for f in lint.lint_file(ROOT / "templates" / "review-scorecard.md", ROOT)], [])

    def test_template_missing_field_fails(self):
        text = (ROOT / "templates" / "review-scorecard.md").read_text().replace("## Dropped Nitpicks", "## Dropped")
        p = self.write("templates/review-scorecard.md", text)
        self.assertIn("scorecard", self.rules(p))


class TestLinks(LintCase):
    def test_good_link_passes(self):
        self.write("guides/voice.md", "# Voice Guide\n\n## Mike's Red Pens\n")
        p = self.write("skills/cf-draft/SKILL.md", "See [voice](../../guides/voice.md) and [pens](../../guides/voice.md#mikes-red-pens).\n")
        self.assertEqual(self.rules(p), [])

    def test_broken_file_link_fails(self):
        p = self.write("README.md", "See [missing](guides/none.md).\n")
        self.assertIn("link", self.rules(p))

    def test_broken_anchor_fails(self):
        self.write("guides/voice.md", "# Voice Guide\n")
        p = self.write("README.md", "See [x](guides/voice.md#no-such-heading).\n")
        self.assertIn("link", self.rules(p))

    def test_external_links_ignored(self):
        p = self.write("README.md", "[site](https://example.com/x) and [mail](mailto:hello@example.com)\n")
        self.assertEqual(self.rules(p), [])

    def test_links_in_code_ignored(self):
        bt = chr(96)
        p = self.write("README.md", f"Wrap it as {bt}md:max-w-[<vbw>px] mx-auto{bt}.\n\n{bt * 3}\n[x](nope.md)\n{bt * 3}\n")
        self.assertEqual(self.rules(p), [])


class TestCli(LintCase):
    def test_exit_codes(self):
        good = self.write("runs/x/article.md", "Clean copy.\n")
        self.assertEqual(self.run_cli(good).returncode, 0)
        bad = self.write("runs/x/bad.md", f"Bad {EM} dash.\n")
        r = self.run_cli(bad)
        self.assertEqual(r.returncode, 1)
        self.assertIn("[dash]", r.stdout)
        self.assertEqual(self.run_cli(self.dir / "missing.md").returncode, 2)

    def test_repository_passes(self):
        r = self.run_cli()
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("PASS", r.stdout)

    def test_repository_has_no_internal_paths_or_personal_handle(self):
        for path in lint.collect([str(ROOT)]):
            text = path.read_text(encoding="utf-8").lower()
            self.assertNotIn(INTERNAL, text, str(path))
            if not lint.is_rule_definition(path.relative_to(ROOT).as_posix()):
                self.assertNotIn(PERSONAL_X.lower(), text, str(path))



class TestSmbAcronym(LintCase):
    def test_smb_fails_in_article(self):
        p = self.write("runs/x/article.md", "Useful ideas for SMB owners.\n")
        self.assertIn("forbidden-term", self.rules(p))

    def test_smb_is_case_insensitive(self):
        for word in ("smb", "Smb", "SMBs"):
            p = self.write("runs/x/article.md", f"Notes for {word} readers.\n")
            self.assertIn("forbidden-term", self.rules(p), word)

    def test_smb_message_suggests_plain_words(self):
        p = self.write("runs/x/article.md", "Useful ideas for SMB owners.\n")
        msgs = " ".join(f.message for f in lint.lint_file(p, self.dir))
        self.assertIn("small businesses", msgs)
        self.assertIn("small and mid-sized businesses", msgs)

    def test_smb_inside_word_passes(self):
        p = self.write("runs/x/article.md", "The smbx and asmbly names are not the acronym.\n")
        self.assertEqual(self.rules(p), [])

    def test_plain_words_pass(self):
        p = self.write("runs/x/article.md", "Useful ideas for small and mid-sized businesses.\n")
        self.assertEqual(self.rules(p), [])

    def test_rule_definition_may_state_the_rule(self):
        p = self.write("guides/voice.md", 'Never use the "SMB" acronym.\n')
        self.assertEqual(self.rules(p), [])

    def test_rule_definition_strict_flags_smb(self):
        p = self.write("guides/voice.md", 'Never use the "SMB" acronym.\n')
        self.assertIn("forbidden-term", self.rules(p, strict=True))

    def test_social_copy_flags_smb(self):
        p = self.write("runs/x/social.md", "A tip for SMBs.\n")
        self.assertIn("forbidden-term", self.rules(p))


class TestGuideLinksOutsideRepo(LintCase):
    BRIEF = "Follows [voice]({}guides/voice.md), including Mike's Red Pens.\n"

    def test_template_brief_in_repo_passes(self):
        self.assertEqual([f.rule for f in lint.lint_file(ROOT / "templates" / "brief.md", ROOT)], [])

    def test_in_repo_brief_with_root_links_passes(self):
        p = self.write("runs/x/brief.md", self.BRIEF.format("/"))
        self.assertEqual(self.rules(p), [])

    def test_in_repo_brief_with_relative_links_passes(self):
        p = self.write("runs/x/brief.md", self.BRIEF.format("../../"))
        self.assertEqual(self.rules(p), [])

    def test_in_repo_broken_relative_guide_still_fails(self):
        folder = ROOT / "runs" / "lint-link-test"
        folder.mkdir(parents=True, exist_ok=True)
        self.addCleanup(lambda: folder.exists() and (folder / "brief.md").unlink() or folder.rmdir())
        p = folder / "brief.md"
        p.write_text("See [voice](../guides/voice.md).\n")
        self.assertIn("link", [f.rule for f in lint.lint_file(p, ROOT)])

    def test_in_repo_run_brief_relative_links_pass(self):
        folder = ROOT / "runs" / "lint-link-test"
        folder.mkdir(parents=True, exist_ok=True)
        self.addCleanup(lambda: folder.exists() and (folder / "brief.md").unlink() or folder.rmdir())
        p = folder / "brief.md"
        p.write_text(self.BRIEF.format("../../"))
        self.assertEqual([f.rule for f in lint.lint_file(p, ROOT)], [])

    def out_of_repo(self, text):
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        folder = pathlib.Path(other.name) / "content-run"
        folder.mkdir()
        p = folder / "brief.md"
        p.write_text(text)
        return p

    def test_out_of_repo_brief_with_parent_guide_links_passes(self):
        p = self.out_of_repo(self.BRIEF.format("../") + "See [brand](../../guides/brand.md) and [style](../guides/style.md).\n")
        self.assertEqual([f.rule for f in lint.lint_file(p, ROOT)], [])

    def test_out_of_repo_brief_with_bare_guide_links_passes(self):
        p = self.out_of_repo(self.BRIEF.format("") + "See [diagrams](guides/diagrams.md).\n")
        self.assertEqual([f.rule for f in lint.lint_file(p, ROOT)], [])

    def test_out_of_repo_brief_with_root_links_passes(self):
        p = self.out_of_repo(self.BRIEF.format("/"))
        self.assertEqual([f.rule for f in lint.lint_file(p, ROOT)], [])

    def test_out_of_repo_template_copy_passes_cli(self):
        other = tempfile.TemporaryDirectory()
        self.addCleanup(other.cleanup)
        p = pathlib.Path(other.name) / "brief.md"
        p.write_text((ROOT / "templates" / "brief.md").read_text())
        r = self.run_cli(p)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_out_of_repo_missing_guide_fails(self):
        p = self.out_of_repo("See [missing](../guides/none.md).\n")
        self.assertIn("link", [f.rule for f in lint.lint_file(p, ROOT)])

    def test_out_of_repo_guide_anchor_is_checked(self):
        p = self.out_of_repo("See [pens](../guides/voice.md#no-such-heading).\n")
        self.assertIn("link", [f.rule for f in lint.lint_file(p, ROOT)])

    def test_out_of_repo_non_guide_broken_link_fails(self):
        p = self.out_of_repo("See [other](../templates/none.md).\n")
        self.assertIn("link", [f.rule for f in lint.lint_file(p, ROOT)])


class TestReviewPage(LintCase):
    def test_review_page_passes_lint(self):
        page = ROOT / "templates" / "review-page.html"
        self.assertEqual([str(f) for f in lint.lint_file(page, ROOT)], [])
        self.assertEqual([str(f) for f in lint.lint_file(page, ROOT, strict=True)], [])

    def test_review_page_uses_antique_gold_and_has_slots(self):
        text = (ROOT / "templates" / "review-page.html").read_text()
        self.assertIn("#945D17", text)
        for slot in ("{{ARTICLE_HTML}}", "{{DIAGRAM_SRC}}", "{{SCORECARD_HTML}}", "{{SOCIAL_DRAFT}}"):
            self.assertIn(slot, text)
        self.assertNotIn("\u2014", text)
        self.assertNotIn("\u2013", text)

if __name__ == "__main__":
    unittest.main()
