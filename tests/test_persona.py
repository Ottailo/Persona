import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

PERSONA_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PERSONA_DIR))
import persona  # noqa: E402


CLEAN_PROSE = """We cut API latency from 420ms to 110ms by batching database reads.
Code blocks like `leverage --robust` and URLs https://example.com/delve--here are ignored.
"""

DIRTY_PROSE = """Let's dive in! We leverage a robust, seamless architecture — not just fast, but pivotal.
Thoughts?
"""

CLEAN_CV = """# Jane Doe

## Experience
- Built FastAPI policy engine handling 12,000 requests/day with PostgreSQL and Redis.
- Reduced CI test runtime from 14 minutes to 3 minutes by sharding Pytest workers.

## Technical Skills
Python, FastAPI, PostgreSQL, Docker, TypeScript

## Education
B.Sc. Computer Science, 2022
"""

SAMPLE_JD = """Seeking a Backend Engineer with Python, FastAPI, PostgreSQL, and Docker experience."""

GOOD_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 256 256">
  <title>Demo Brand Mark</title>
  <path d="M16 16 H240 V240 H16 Z" fill="#111111"/>
</svg>
"""

BAD_SVG = """<svg xmlns="http://www.w3.org/2000/svg">
  <text x="10" y="20">Brand</text>
  <image href="logo.png" width="50" height="50"/>
</svg>
"""


class TestPersona(unittest.TestCase):
    def test_humanize_lint_passes_clean_prose(self):
        report = persona.lint_humanize(CLEAN_PROSE)
        self.assertEqual(report["summary"]["fail"], 0)
        self.assertEqual(report["score"], 100)

    def test_humanize_lint_flags_ai_tells_and_max_chars(self):
        report = persona.lint_humanize(DIRTY_PROSE, max_chars=20)
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("em-dash", codes)
        self.assertIn("ai-cliche", codes)
        self.assertIn("fluff-staging", codes)
        self.assertIn("not-x-but-y", codes)
        self.assertIn("engagement-bait", codes)
        self.assertIn("max-chars", codes)
        self.assertGreater(report["summary"]["fail"], 0)

    def test_ats_check_scores_cv_and_jd(self):
        report = persona.check_ats(CLEAN_CV, jd_text=SAMPLE_JD)
        self.assertEqual(report["summary"]["fail"], 0)
        self.assertEqual(report["facts"]["quantification_ratio"], 1.0)
        self.assertGreaterEqual(report["facts"]["keyword_match_pct"], 80.0)

    def test_ats_check_flags_missing_sections_and_tables(self):
        bad_cv = "| Col1 | Col2 |\n| --- | --- |\n- Did some work\n"
        report = persona.check_ats(bad_cv)
        codes = {f["code"] for f in report["findings"]}
        self.assertIn("parser-hostile-table", codes)
        self.assertIn("missing-section-experience", codes)
        self.assertGreater(report["summary"]["fail"], 0)

    def test_svg_check_valid_and_invalid(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            good_p = tmp_dir / "good.svg"
            bad_p = tmp_dir / "bad.svg"
            good_p.write_text(GOOD_SVG, encoding="utf-8")
            bad_p.write_text(BAD_SVG, encoding="utf-8")

            good_r = persona.check_svg(good_p)
            self.assertEqual(good_r["summary"]["fail"], 0)
            self.assertEqual(good_r["score"], 100)

            bad_r = persona.check_svg(bad_p)
            codes = {f["code"] for f in bad_r["findings"]}
            self.assertIn("missing-viewbox", codes)
            self.assertIn("live-text", codes)
            self.assertIn("raster-image", codes)
            self.assertGreater(bad_r["summary"]["fail"], 0)

    def test_cli_entrypoints(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            svg_p = tmp_dir / "mark.svg"
            svg_p.write_text(GOOD_SVG, encoding="utf-8")
            res = subprocess.run(
                [sys.executable, str(PERSONA_DIR / "persona.py"), "svg-check", str(svg_p), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            payload = json.loads(res.stdout)
            self.assertEqual(payload["total_fail"], 0)

    def test_voice_score_active_concrete_vs_robotic_passive(self):
        good_text = (
            "We cut API latency from 420ms to 110ms. "
            "First, I profiled the PostgreSQL query plan and removed three sequential scans. "
            "Then we shipped a Redis cache layer in two days, saving 14 hours of compute weekly. "
            "It worked."
        )
        good = persona.score_voice(good_text)
        self.assertEqual(good["summary"]["fail"], 0)
        self.assertGreaterEqual(good["facts"]["active_voice_ratio"], 0.75)
        self.assertGreater(good["facts"]["burstiness_cv"], 0.22)
        self.assertEqual(good["facts"]["banned_word_count"], 0)

        bad_text = (
            "The system was leveraged to deliver a seamless experience. "
            "The architecture was designed to be robust and pivotal. "
            "The workflow was utilized to elevate team synergy. "
            "The platform was built to showcase intricate results."
        )
        bad = persona.score_voice(bad_text)
        codes = {f["code"] for f in bad["findings"]}
        self.assertIn("low-active-voice", codes)
        self.assertIn("banned-ai-density", codes)
        self.assertGreater(bad["summary"]["fail"], 0)

    def test_star_lint_balanced_quantified_vs_missing_and_unquantified(self):
        good_star = """## Situation
Our checkout API timed out during peak Friday traffic across 12,000 daily users.

## Task
I needed to cut p99 latency under 200ms within two weeks before the holiday launch.

## Action
I profiled the database queries, added composite indexes on order_id, and replaced synchronous webhook calls with a Redis queue. I also wrote load tests simulating 500 concurrent requests.

## Result
Latency dropped from 1,400ms to 135ms (90% reduction), checkout errors fell to 0.1%, and we processed $480,000 in weekend volume with zero downtime.
"""
        good = persona.lint_star(good_star)
        self.assertEqual(good["summary"]["fail"], 0)
        self.assertEqual(good["score"], 100)
        self.assertGreater(good["facts"]["result_metric_count"], 0)

        bad_star = """## Situation
Everything was slow and difficult for the team.

## Action
We worked hard to improve the system.

## Result
Things got much better and everyone was happy.
"""
        bad = persona.lint_star(bad_star)
        codes = {f["code"] for f in bad["findings"]}
        self.assertIn("missing-star-sections", codes)
        self.assertIn("unquantified-result", codes)
        self.assertGreater(bad["summary"]["fail"], 0)

    def test_voice_and_star_cli_subcommands(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_dir = Path(tmp)
            star_p = tmp_dir / "story.md"
            star_p.write_text(
                "## Situation\nTraffic spiked 3x.\n## Task\nStabilize API.\n"
                "## Action\nI added rate limiting and Redis caching across 4 endpoints.\n"
                "## Result\nReduced 500 errors by 98% and saved $1,200/month.\n",
                encoding="utf-8",
            )
            s_res = subprocess.run(
                [sys.executable, str(PERSONA_DIR / "persona.py"), "star-lint", str(star_p), "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(s_res.returncode, 0, s_res.stderr)
            self.assertEqual(json.loads(s_res.stdout)["command"], "star-lint")

            v_res = subprocess.run(
                [sys.executable, str(PERSONA_DIR / "persona.py"), "voice-score", "I shipped 3 fixes today. Latency fell 40%.", "--json"],
                capture_output=True,
                text=True,
                check=False,
            )
            self.assertEqual(v_res.returncode, 0, v_res.stderr)
            self.assertEqual(json.loads(v_res.stdout)["command"], "voice-score")

    def test_ste80_tells_numeric_en_dash_and_fidelity_check(self):
        # Numeric en-dash range passes; chatbot/ing-rider/repeated-opening detected
        clean_range = persona.lint_humanize("We ran 2020–2026 benchmarks.")
        self.assertEqual(clean_range["summary"]["fail"], 0)

        tells = persona.lint_humanize(
            "Great question! We built a comprehensive system, highlighting key wins.\n"
            "We shipped fast. We tested it. We deployed it."
        )
        codes = {f["code"] for f in tells["findings"]}
        self.assertIn("chatbot-tell", codes)
        self.assertIn("ai-cliche", codes)
        self.assertIn("ing-rider", codes)
        self.assertIn("repeated-opening", codes)

        fid_bad = persona.check_fidelity(
            "Use `sync_vps.py` to deploy 11 tools to https://example.com.",
            "Deploy tools to production.",
        )
        self.assertFalse(fid_bad["passed"])
        self.assertEqual(fid_bad["dropped_numbers"], ["11"])
        self.assertEqual(fid_bad["dropped_code"], ["sync_vps.py"])
        self.assertEqual(fid_bad["dropped_urls"], ["https://example.com"])

        fid_good = persona.check_fidelity(
            "Deploy 11 tools to https://example.com.",
            "We deployed 11 tools at https://example.com today",
        )
        self.assertTrue(fid_good["passed"])

    def test_studio_installer_check_json(self) -> None:
        install_py = Path(__file__).resolve().parents[1] / "setup" / "install.py"
        proc = subprocess.run([sys.executable, str(install_py), "--check", "--json"], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        payload = json.loads(proc.stdout)
        self.assertEqual(payload["studio"], "Persona")
        self.assertIn("core", payload["profiles"])


if __name__ == "__main__":
    unittest.main()
