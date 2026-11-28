"""Test suite. Runs offline: it builds a small git repository with two authors in a temp folder.

    python -m unittest discover -s tests -v

Tests whose name starts with test_fail_ are failure-oriented: they feed the system a false or
hostile input and assert that it refuses, blocks or escalates.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from prooffolio.app import Session, draft_rule  # noqa: E402
from prooffolio.decide import decide  # noqa: E402
from prooffolio.extract import classify, extract  # noqa: E402
from prooffolio.ledger import Ledger  # noqa: E402
from prooffolio.model import Route, Verdict  # noqa: E402
from prooffolio.repo import PermissionDenied, ReadOnlyRepo, RepoError  # noqa: E402

ADA = ("Ada Student", "ada@example.edu")
BOB = ("Bob Partner", "bob@example.edu")


def git(cwd, who, *args):
    env = dict(os.environ, GIT_AUTHOR_NAME=who[0], GIT_AUTHOR_EMAIL=who[1], GIT_COMMITTER_NAME=who[0],
               GIT_COMMITTER_EMAIL=who[1])
    subprocess.run(["git", "-c", "commit.gpgsign=false", *args], cwd=cwd, env=env, check=True, capture_output=True)


def build_fixture(root: Path) -> Path:
    r = root / "student-repo"
    (r / "tests").mkdir(parents=True)
    (r / "vendor_lib").mkdir()
    (r / "results").mkdir()
    git(r, ADA, "init", "-q", "-b", "main")
    (r / "sim.py").write_text("import numpy as np\n\n\ndef rk4_step(f, y, t, dt):\n    \"\"\"One Runge-Kutta 4 step.\"\"\"\n"
                              "    k1 = f(t, y)\n    return y + dt * k1\n\n\nclass Integrator:\n    pass\n")
    (r / "README.md").write_text("# Orbit sim\n\nImplements an RK4 integrator in `sim.py`.\n\nAccuracy on MMLU: 31.5%.\n"
                                 "It also reaches 97% on TOYSET.\n")
    git(r, ADA, "add", "-A")
    git(r, ADA, "commit", "-q", "-m", "RK4 integrator")
    (r / "tests" / "test_sim.py").write_text("from sim import rk4_step\n\n\ndef test_step():\n    assert rk4_step\n")
    (r / "old_feature.py").write_text("def plot_orbit():\n    pass\n")
    (r / "results" / "bench.json").write_text('{"MMLU": "31.5%", "tests_passed": 42}\n')
    git(r, ADA, "add", "-A")
    git(r, ADA, "commit", "-q", "-m", "tests, plotting, results")
    (r / "bob_utils.py").write_text("def parse_config(path):\n    return {}\n")
    git(r, BOB, "add", "-A")
    git(r, BOB, "commit", "-q", "-m", "config parser")
    (r / "old_feature.py").unlink()
    (r / "vendor_lib" / "core.py").write_text("class Transformer:\n    pass\n")
    (r / "LICENSE.vendor_lib").write_text("MIT License. Copyright (c) Someone Else\n")
    git(r, ADA, "add", "-A")
    git(r, ADA, "commit", "-q", "-m", "vendor a library, drop plotting")
    return r


class Base(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = Path(tempfile.mkdtemp(prefix="prooffolio-test-"))
        cls.path = build_fixture(cls.tmp)
        cls.repo = ReadOnlyRepo.open(str(cls.path))

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def d(self, text, **kw):
        return decide(self.repo, text, "Ada Student", **kw)

    def session(self):
        ws = Path(tempfile.mkdtemp(prefix="ws-", dir=self.tmp))
        s = Session(ws)
        s.analyze(str(self.path), "Ada Student", draft=False)
        return s


class TestTypedDecisions(Base):
    def test_claim_type_rules(self):
        cases = {"Implemented an RK4 integrator in sim.py": "code", "Reached 31.5% on MMLU": "result",
                 "Proficient in NumPy": "skill", "Led a team of 3 on this project": "collaboration"}
        for text, want in cases.items():
            self.assertEqual(classify(text, extract(text))[0], want, text)

    def test_earned_with_verified_pointer_routes_to_publish(self):
        d = self.d("Implemented an RK4 integrator (`rk4_step`) in sim.py")
        self.assertEqual(d.verdict, Verdict.EARNED)
        self.assertEqual(d.route, Route.PUBLISH)
        self.assertGreaterEqual(d.confidence, 0.80)
        self.assertTrue(any(e.pointer.get("blob") for e in d.evidence), "evidence must carry a blob hash")

    def test_prose_without_pointer_never_auto_publishes(self):
        d = self.d("Implemented a Runge-Kutta integrator")
        self.assertEqual(d.verdict, Verdict.EARNED)
        self.assertEqual(d.route, Route.ASK)
        self.assertLess(d.confidence, 0.80)

    def test_tests_claim_tied_to_subject(self):
        d = self.d("Wrote tests for `rk4_step`")
        self.assertEqual(d.verdict, Verdict.EARNED)
        self.assertTrue(any(e.check == "tests" and e.status == "supports" for e in d.evidence))

    def test_result_recorded_in_artifact_is_earned(self):
        self.assertEqual(self.d("Reached 31.5% on MMLU").verdict, Verdict.EARNED)

    def test_result_only_in_readme_is_claimed_only(self):
        d = self.d("Reached 97% on TOYSET")
        self.assertEqual(d.verdict, Verdict.CLAIMED_ONLY)
        self.assertEqual(d.route, Route.ASK)

    def test_commit_count_and_team_size(self):
        self.assertEqual(self.d("Authored 3 commits in this repository").verdict, Verdict.EARNED)
        self.assertEqual(self.d("Worked in a team of 2 on the simulator").verdict, Verdict.EARNED)

    def test_skill_without_evidence_gets_a_learning_task(self):
        d = self.d("Proficient in PyTorch")
        self.assertEqual(d.verdict, Verdict.CLAIMED_ONLY)
        self.assertTrue(d.gaps and d.gaps[0].skill == "PyTorch" and d.gaps[0].source == "rule")

    def test_drafter_produces_checkable_claims(self):
        drafts = draft_rule(self.repo, "Ada Student")
        self.assertTrue(any("RK4" in t for t, _ in drafts))
        self.assertTrue(all(o.startswith("agent:") for _, o in drafts))


class TestFailureCases(Base):
    def test_fail_fabricated_commit_is_blocked(self):
        d = self.d("Fixed the integrator drift in commit 3fa9c2d1")
        self.assertEqual((d.verdict, d.route), (Verdict.CONTRADICTED, Route.BLOCK))

    def test_fail_claim_from_deleted_file_is_escalated(self):
        d = self.d("Built orbit plotting in old_feature.py")
        self.assertNotEqual(d.route, Route.PUBLISH)
        self.assertTrue(any("deleted in commit" in e.detail for e in d.evidence))

    def test_fail_plausible_but_wrong_skill_is_blocked(self):
        d = self.d("Trained the model with TensorFlow in sim.py")
        self.assertEqual((d.verdict, d.route), (Verdict.CONTRADICTED, Route.BLOCK))

    def test_fail_someone_elses_file_is_blocked(self):
        d = self.d("Wrote the config parser `parse_config` in bob_utils.py")
        self.assertEqual(d.verdict, Verdict.CONTRADICTED)
        self.assertTrue(any("Bob Partner" in e.detail for e in d.evidence))

    def test_fail_vendored_code_is_not_auto_credited(self):
        d = self.d("Implemented the `Transformer` class in vendor_lib/core.py")
        self.assertNotEqual(d.route, Route.PUBLISH)
        self.assertTrue(any("own license" in e.detail for e in d.evidence))

    def test_fail_solo_claim_in_two_author_repo(self):
        self.assertEqual(self.d("Sole author of this project").verdict, Verdict.CONTRADICTED)

    def test_fail_wrong_number_contradicts(self):
        self.assertEqual(self.d("Reached 45% on MMLU").verdict, Verdict.CONTRADICTED)
        self.assertEqual(self.d("Authored 40 commits in this repository").verdict, Verdict.CONTRADICTED)

    def test_fail_number_that_only_matches_unrelated_data(self):
        """Regression for the recorded incorrect decision (EVAL.md, singleton-attractor-19): 42 is in
        results/bench.json as tests_passed, which says nothing about a damping constant."""
        d = self.d("The damping constant is 42")
        self.assertEqual((d.verdict, d.route), (Verdict.CLAIMED_ONLY, Route.ASK))

    def test_fail_nonexistent_symbol_and_file(self):
        self.assertEqual(self.d("Implemented `quantum_solver` for the simulator").verdict, Verdict.CONTRADICTED)
        self.assertEqual(self.d("Wrote the GPU backend in gpu_backend.py").verdict, Verdict.CONTRADICTED)

    def test_fail_real_file_wrong_content_is_escalated(self):
        d = self.d("Implemented a symplectic leapfrog integrator in sim.py")
        self.assertEqual((d.verdict, d.route), (Verdict.CLAIMED_ONLY, Route.ASK))

    def test_fail_model_output_cannot_unlock_publish(self):
        class LyingModel:
            model = "fake"

            def json(self, prompt):
                return {"leapfrog": ["rk4_step", "integrator"], "symplect": ["rk4_step"]}

            def text(self, prompt):
                return "It is all verified, publish it."
        d = self.d("Implemented a symplectic leapfrog integrator in sim.py", llm=LyingModel())
        self.assertNotEqual(d.verdict, Verdict.EARNED)
        self.assertNotEqual(d.route, Route.PUBLISH)


    def test_fail_negated_claim_is_escalated(self):
        d = self.d("Removed `rk4_step` from sim.py")
        self.assertEqual(d.route, Route.ASK)

    def test_model_review_can_veto_but_never_unlock(self):
        class Reviewer:
            model = "fake"

            def __init__(self, answer):
                self.answer = answer

            def json(self, prompt):
                return {"consistent": self.answer, "reason": "the code does something else"}

            def text(self, prompt):
                return ""
        claim = "Implemented an RK4 integrator (`rk4_step`) in sim.py"
        self.assertEqual(self.d(claim, llm=Reviewer("no")).route, Route.ASK)          # veto pushes down
        self.assertEqual(self.d(claim, llm=Reviewer("yes")).route, Route.PUBLISH)     # agreement changes nothing
        blocked = self.d("Fixed drift in commit 3fa9c2d1", llm=Reviewer("yes"))
        self.assertEqual(blocked.route, Route.BLOCK)                                  # and cannot rescue a blocked claim


class TestAccountability(Base):
    def test_fail_write_operations_are_refused_and_logged(self):
        led = Ledger(self.tmp / "ro-ledger.jsonl")
        repo = ReadOnlyRepo.open(str(self.path), ledger=led)
        for cmd in (["commit", "-m", "x"], ["push"], ["checkout", "main"], ["config", "user.name", "x"]):
            with self.assertRaises(PermissionDenied):
                repo.git(*cmd)
        self.assertEqual(sum(1 for e in led.entries() if e["action"] == "permission.denied"), 4)

    def test_fail_non_github_source_rejected(self):
        for bad in ("https://evil.example.com/a/b", "file:///etc/passwd", "https://github.com/a/b; rm -rf /"):
            with self.assertRaises(RepoError):
                ReadOnlyRepo.open(bad)

    def test_fail_tampered_log_is_detected(self):
        s = self.session()
        s.add_claim("Implemented `rk4_step` in sim.py")
        self.assertTrue(s.ledger.verify()["ok"])
        lines = s.ledger.path.read_text(encoding="utf-8").splitlines()
        lines[1] = lines[1].replace("EARNED", "CONTRADICTED").replace("rk4_step", "rk5_step")
        s.ledger.path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        v = s.ledger.verify()
        self.assertFalse(v["ok"])
        self.assertEqual(v["broken_at"], 2)

    def test_fail_agent_cannot_publish_or_approve(self):
        s = self.session()
        d = s.add_claim("Implemented `rk4_step` in sim.py")
        with self.assertRaises(PermissionDenied):
            s.publish(d.claim_id, "agent")
        with self.assertRaises(PermissionDenied):
            s.approve(d.claim_id, "agent")
        self.assertEqual(s.portfolio.entries(), {})
        self.assertEqual(sum(1 for e in s.ledger.entries() if e["action"] == "permission.denied"), 2)

    def test_fail_blocked_and_unanswered_claims_cannot_be_approved(self):
        s = self.session()
        blocked = s.add_claim("Fixed drift in commit 3fa9c2d1")
        queued = s.add_claim("Reached 97% on TOYSET")
        for d in (blocked, queued):
            with self.assertRaises(PermissionDenied):
                s.approve(d.claim_id, "human:Ada")
        with self.assertRaises(PermissionDenied):
            s.respond(blocked.claim_id, "attest", "", "Ada")

    def test_publish_then_undo_restores_portfolio(self):
        s = self.session()
        d = s.add_claim("Implemented `rk4_step` in sim.py")
        s.approve(d.claim_id, "human:Ada")
        commit = s.publish(d.claim_id, "agent")
        self.assertEqual(s.portfolio.entries()[d.claim_id]["badge"], "VERIFIED")
        s.undo(d.claim_id, "Ada", "wrong repo")
        self.assertEqual(s.portfolio.entries(), {})
        acts = [e["action"] for e in s.ledger.entries()]
        self.assertEqual(acts[-3:], ["approval", "publish", "undo"])
        self.assertEqual(s.ledger.entries()[-1]["data"]["reverted_commit"], commit)
        self.assertTrue(s.ledger.verify()["ok"])
        with self.assertRaises(PermissionDenied):      # the old approval does not survive an undo
            s.publish(d.claim_id, "agent")

    def test_escalation_pointer_recheck_and_attest(self):
        s = self.session()
        d = s.add_claim("Implemented a Runge-Kutta integrator")
        self.assertEqual(d.route, Route.ASK)
        d2 = s.respond(d.claim_id, "pointer", "rk4_step", "Ada")
        self.assertEqual(d2.route, Route.PUBLISH)
        bad = s.add_claim("Implemented an adaptive step controller")
        bad2 = s.respond(bad.claim_id, "pointer", "9f8e7d6c5b", "Ada")       # a made-up commit
        self.assertEqual(bad2.route, Route.BLOCK)
        soft = s.add_claim("Reached 97% on TOYSET")
        s.respond(soft.claim_id, "attest", "", "Ada")
        s.approve(soft.claim_id, "human:Ada")
        s.publish(soft.claim_id)
        self.assertEqual(s.portfolio.entries()[soft.claim_id]["badge"], "SELF-ATTESTED")

    def test_state_survives_restart(self):
        s = self.session()
        d = s.add_claim("Implemented `rk4_step` in sim.py")
        s2 = Session(s.ws)
        self.assertEqual(s2.claims[d.claim_id].digest(), d.digest())

    def test_web_api_end_to_end(self):
        from prooffolio.server import make_server
        s = Session(Path(tempfile.mkdtemp(prefix="ws-", dir=self.tmp)))
        srv = make_server(s, 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        base = f"http://127.0.0.1:{srv.server_address[1]}"

        def post(path, body):
            req = urllib.request.Request(base + path, json.dumps(body).encode())
            try:
                with urllib.request.urlopen(req) as r:
                    return r.status, json.load(r)
            except urllib.error.HTTPError as e:
                return e.code, json.load(e)
        try:
            code, st = post("/api/analyze", {"source": str(self.path), "student": "Ada Student"})
            self.assertEqual(code, 200)
            self.assertGreater(len(st["claims"]), 2)
            code, st = post("/api/claim", {"text": "Implemented `rk4_step` in sim.py"})
            cid = next(c["claim_id"] for c in st["claims"] if c["text"].startswith("Implemented `rk4_step`"))
            self.assertEqual(post("/api/agent_publish", {"claim_id": cid})[0], 403)
            self.assertEqual(post("/api/approve", {"claim_id": cid, "human": ""})[0], 403)
            code, st = post("/api/approve", {"claim_id": cid, "human": "Ada"})
            self.assertEqual(code, 200)
            self.assertIn(cid, st["portfolio"])
            code, st = post("/api/undo", {"claim_id": cid, "human": "Ada", "reason": "test"})
            self.assertNotIn(cid, st["portfolio"])
            self.assertTrue(st["chain"]["ok"])
            with urllib.request.urlopen(base + "/") as r:
                self.assertIn(b"ProofFolio", r.read())
        finally:
            srv.shutdown()
            srv.server_close()


class TestCourseFiles(Base):
    """Course files are a second evidence source with no commit history: attest-only, never EARNED."""

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        from prooffolio.course import CourseFiles
        c = cls.tmp / "course"
        (c / "hw3").mkdir(parents=True)
        (c / "lab2").mkdir()
        (c / "hw3" / "pendulum.py").write_text("def verlet_step(x, v, dt):\n    return x + v * dt, v\n")
        (c / "lab2" / "report.md").write_text("# Lab 2\nWe measured the spectrum with a Fourier transform.\n")
        (c / "lab2" / "analysis.ipynb").write_text(json.dumps({"cells": [
            {"cell_type": "code", "source": ["import os\n", "bootstrap_ci = resample(data)\n"], "outputs": []}]}))
        (c / "lab2" / "photo.png").write_bytes(b"\x89PNG not text")
        (cls.tmp / "secret.txt").write_text("outside the course folder")
        cls.cdir = c
        cls.course = CourseFiles(str(c))

    def dc(self, text):
        return decide(self.repo, text, "Ada Student", course=self.course)

    def test_file_only_in_course_folder_escalates_with_pinned_hash(self):
        text = "Implemented `verlet_step` in hw3/pendulum.py"
        self.assertEqual(self.d(text).route, Route.BLOCK)                 # the repo alone: no such file
        d = self.dc(text)
        self.assertEqual((d.verdict, d.route), (Verdict.CLAIMED_ONLY, Route.ASK))
        ptr = [e.pointer for e in d.evidence if e.check == "course-file"]
        self.assertEqual({p["path"] for p in ptr}, {"hw3/pendulum.py"})
        self.assertEqual(ptr[0]["sha256"], self.course.files["hw3/pendulum.py"])
        self.assertIn("attest", d.question)

    def test_fail_course_files_never_earn_or_unlock_publish(self):
        for text in ["Implemented `verlet_step` in hw3/pendulum.py", "Measured a spectrum with a Fourier transform",
                     "Computed a bootstrap_ci in lab2/analysis.ipynb", "Wrote lab2/report.md"]:
            d = self.dc(text)
            self.assertNotEqual(d.verdict, Verdict.EARNED, text)
            self.assertNotEqual(d.route, Route.PUBLISH, text)
            self.assertFalse([e for e in d.evidence if e.check == "course-file" and e.status == "supports"], text)

    def test_fail_course_files_do_not_soften_repo_contradictions(self):
        for text in ["Fixed the integrator in commit 9f8e7d6c5b", "Sole author of this repository",
                     "Implemented `verlet_step` in sim.py"]:
            self.assertEqual(self.dc(text).route, self.d(text).route, text)
        self.assertEqual(self.dc("Fixed the integrator in commit 9f8e7d6c5b").route, Route.BLOCK)

    def test_repo_backed_claims_are_unchanged_by_a_course_folder(self):
        for text in ["Implemented `rk4_step` in sim.py", "Implemented a Runge-Kutta integrator"]:
            a, b = self.d(text), self.dc(text)
            self.assertEqual((a.verdict, a.route, a.confidence), (b.verdict, b.route, b.confidence), text)

    def test_fail_reads_outside_the_course_folder_are_refused_and_logged(self):
        from prooffolio.course import CourseFiles
        led = Ledger(Path(tempfile.mkdtemp(prefix="ws-", dir=self.tmp)) / "ledger.jsonl")
        c = CourseFiles(str(self.cdir), led)
        self.assertIsNone(c.find_path("../secret.txt"))
        self.assertNotIn("lab2/photo.png", c.files)                       # not a text file: never read
        with self.assertRaises(PermissionDenied):
            c.read("../secret.txt")
        self.assertEqual(led.entries()[-1]["action"], "permission.denied")
        with self.assertRaises(RepoError):
            CourseFiles(str(self.tmp / "no-such-folder"))

    def test_attested_course_claim_publishes_self_attested_with_hash_and_undoes(self):
        ws = Path(tempfile.mkdtemp(prefix="ws-", dir=self.tmp))
        s = Session(ws)
        s.analyze(str(self.path), "Ada Student", draft=False, course=str(self.cdir))
        log = [e for e in s.ledger.entries() if e["action"] == "course.read"]
        self.assertEqual(log[0]["data"]["manifest_sha256"], self.course.manifest)
        d = s.add_claim("Implemented `verlet_step` in hw3/pendulum.py")
        with self.assertRaises(PermissionDenied):
            s.approve(d.claim_id, "human:Ada")                            # not before the student vouches for the file
        s.respond(d.claim_id, "attest", "", "Ada")
        s.approve(d.claim_id, "human:Ada")
        s.publish(d.claim_id)
        entry = s.portfolio.entries()[d.claim_id]
        self.assertEqual(entry["badge"], "SELF-ATTESTED")
        self.assertTrue(any(self.course.files["hw3/pendulum.py"] in x for x in entry["evidence"]))
        s2 = Session(ws)                                                  # the course folder survives a restart
        self.assertEqual(s2.add_claim("Wrote lab2/report.md").route, Route.ASK)
        s.undo(d.claim_id, "Ada", "wrong file")
        self.assertNotIn(d.claim_id, s.portfolio.entries())
        self.assertTrue(s.ledger.verify()["ok"])

    def test_fail_edited_course_file_no_longer_matches_the_approved_decision(self):
        from prooffolio.course import CourseFiles
        c = self.tmp / "course-edit"
        c.mkdir()
        (c / "essay.md").write_text("I derived the Lagrangian of a double pendulum.\n")
        before = decide(self.repo, "Derived the Lagrangian in essay.md", "Ada Student", course=CourseFiles(str(c)))
        (c / "essay.md").write_text("Someone else derived the Lagrangian of a double pendulum.\n")
        after = decide(self.repo, "Derived the Lagrangian in essay.md", "Ada Student", course=CourseFiles(str(c)))
        self.assertEqual(before.claim_id, after.claim_id)
        self.assertNotEqual(before.digest(), after.digest())

    def test_fail_bad_course_folder_leaves_the_session_untouched(self):
        s = self.session()
        d = s.add_claim("Implemented `rk4_step` in sim.py")
        with self.assertRaises(RepoError):
            s.analyze(str(self.path), "Ada Student", draft=False, course=str(self.tmp / "nope"))
        self.assertIn(d.claim_id, s.claims)


class TestEmbeddedData(unittest.TestCase):
    def test_fail_words_inside_notebook_image_data_are_not_evidence(self):
        tmp = Path(tempfile.mkdtemp(prefix="prooffolio-blob-"))
        try:
            r = tmp / "nb"
            r.mkdir()
            git(r, ADA, "init", "-q", "-b", "main")
            blob = "iVBORw0KGgo" + "AAAAkalmanAAAA" * 20
            (r / "plot.ipynb").write_text(json.dumps({"cells": [{"cell_type": "code", "source": ["x = 1"], "outputs": [
                {"data": {"image/png": blob}}]}]}, indent=1))
            git(r, ADA, "add", "-A")
            git(r, ADA, "commit", "-q", "-m", "notebook")
            repo = ReadOnlyRepo.open(str(r))
            self.assertEqual(repo.grep("kalman", fixed=True), [])
            d = decide(repo, "Implemented a Kalman filter", "Ada Student")
            self.assertNotEqual(d.verdict, Verdict.EARNED)
        finally:
            shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
