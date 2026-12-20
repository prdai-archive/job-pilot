import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT / "scripts"))

import apply as cli  # noqa: E402


class TestJobPilotCLI(unittest.TestCase):
    def test_normalize_url_strips_tracking_params(self) -> None:
        a = "https://boards.greenhouse.io/acme/jobs/12345/?utm_source=linkedin&gh_src=abc&role=swe"
        b = "https://boards.greenhouse.io/acme/jobs/12345?role=swe&ref=hn"
        self.assertEqual(cli.normalize_url(a), cli.normalize_url(b))
        self.assertEqual(
            cli.normalize_url(a),
            "https://boards.greenhouse.io/acme/jobs/12345?role=swe",
        )

    def test_pii_detector_allows_examples_and_flags_real_pii(self) -> None:
        safe = "Contact alex@example.com or +1-555-010-0199 or user@users.noreply.github.com"
        self.assertEqual(cli.check_file_content_for_pii("README.md", safe), [])

        unsafe = "Email " + "realperson" + "@gmail.com or call " + "+44 " + "7700 900123"
        issues = cli.check_file_content_for_pii("leak.txt", unsafe)
        self.assertEqual(len(issues), 2)

    def test_jobs_dedupe_update_and_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            db = tmp_path / "tracker.sqlite"
            html_out = tmp_path / "dashboard.html"

            # Add first job
            res1 = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/apply.py"),
                    "jobs",
                    "--db",
                    str(db),
                    "add",
                    "--company",
                    "Acme Labs",
                    "--role",
                    "AI Engineer",
                    "--url",
                    "https://jobs.ashbyhq.com/acme/123?utm_source=x",
                    "--location",
                    "Remote",
                    "--board",
                    "Ashby",
                    "--fit-score",
                    "88",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            data1 = json.loads(res1.stdout)
            self.assertFalse(data1["duplicate"])
            job_id = data1["job"]["id"]

            # Duplicate URL with different tracking param
            res2 = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/apply.py"),
                    "jobs",
                    "--db",
                    str(db),
                    "add",
                    "--company",
                    "Acme Labs",
                    "--role",
                    "AI Engineer",
                    "--url",
                    "https://jobs.ashbyhq.com/acme/123/?ref=yc",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            data2 = json.loads(res2.stdout)
            self.assertTrue(data2["duplicate"])
            self.assertEqual(data2["job"]["id"], job_id)

            # Update status to applied
            res3 = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/apply.py"),
                    "jobs",
                    "--db",
                    str(db),
                    "update",
                    "--id",
                    str(job_id),
                    "--status",
                    "applied",
                    "--notes",
                    "Submitted via Ashby",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            data3 = json.loads(res3.stdout)
            self.assertEqual(data3["job"]["status"], "applied")
            self.assertTrue(data3["job"]["applied_at"])

            # Generate HTML dashboard
            subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/apply.py"),
                    "report",
                    "--db",
                    str(db),
                    "--output",
                    str(html_out),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            html_content = html_out.read_text(encoding="utf-8")
            self.assertIn("Acme Labs", html_content)
            self.assertIn("AI Engineer", html_content)
            self.assertIn("applied", html_content)

    def test_answers_missing_set_and_qa(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            profile = tmp_path / "profile.json"
            answers = tmp_path / "answers.json"
            profile.write_text((REPO_ROOT / "templates/profile.example.json").read_text())
            answers.write_text((REPO_ROOT / "templates/answers.example.json").read_text())

            miss = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/apply.py"),
                    "answers",
                    "--profile",
                    str(profile),
                    "--answers",
                    str(answers),
                    "missing",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            missing_data = json.loads(miss.stdout)
            self.assertIn("work_authorization.requires_visa_sponsorship", missing_data["answers"])

            subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/apply.py"),
                    "answers",
                    "--answers",
                    str(answers),
                    "set",
                    "--path",
                    "work_authorization.requires_visa_sponsorship",
                    "--value",
                    "Yes, H-1B/Skilled Worker",
                ],
                check=True,
                capture_output=True,
            )

            subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/apply.py"),
                    "answers",
                    "--answers",
                    str(answers),
                    "add-qa",
                    "--question",
                    "What is your earliest start date?",
                    "--answer",
                    "Immediately",
                    "--tags",
                    "timing,greenhouse",
                ],
                check=True,
                capture_output=True,
            )

            srch = subprocess.run(
                [
                    sys.executable,
                    str(REPO_ROOT / "scripts/apply.py"),
                    "answers",
                    "--answers",
                    str(answers),
                    "search",
                    "--query",
                    "start date",
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            found = json.loads(srch.stdout)["matches"]
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0]["answer"], "Immediately")

    def test_render_pdf_produces_valid_pdf_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            src = tmp_path / "cl.md"
            dst = tmp_path / "cl.pdf"
            src.write_text(
                "# Cover Letter\n\nDear Hiring Team,\n\nI built **distributed systems** — including an event pipeline.\n\n- Reduced p99 latency by 38%\n",
                encoding="utf-8",
            )
            cli.write_simple_pdf(src.read_text(encoding="utf-8"), dst, title="Alex Rivera", author="Alex Rivera")
            raw = dst.read_bytes()
            self.assertTrue(raw.startswith(b"%PDF-1.4"))
            self.assertIn(b"%%EOF", raw)
            self.assertIn(b"Reduced p99 latency by 38%", raw)


if __name__ == "__main__":
    unittest.main()
