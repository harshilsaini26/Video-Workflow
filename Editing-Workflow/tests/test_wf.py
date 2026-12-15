"""wf.py: one entry point for every profile. It only calls what exists: the README's install steps, each suite's own
test command, the preflight, a stage's gate scripts, the hand-off, and the opt-in render."""
import os, re, subprocess, sys, tempfile, shutil, unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))          # Editing-Workflow
README = os.path.join(os.path.dirname(ROOT), "README.md")


def wf(*args, cwd=None):
    return subprocess.run([sys.executable, os.path.join(ROOT, "wf.py")] + list(args), capture_output=True, text=True,
                          encoding="utf-8", errors="replace", cwd=cwd)


class Wf(unittest.TestCase):
    def test_install_dry_run_lists_the_readme_copy_steps(self):
        with open(README, encoding="utf-8") as f:
            readme = f.read()
        for profile in ("longform", "reels", "explainer"):
            r = wf("install", profile, "--dry-run")
            self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
            want = [l.strip() for l in readme.splitlines() if l.startswith("cp ") and "/%s/" % profile in l]
            self.assertTrue(want, profile)
            for line in want:
                self.assertIn(line, r.stdout, (profile, line))

    def test_install_copies_for_real(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        os.symlink(ROOT, os.path.join(d, "Editing-Workflow"))
        r = wf("install", "reels", "--to", d)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(d, ".claude", "skills", "reels", "scripts", "reels-handoff.py")))
        self.assertTrue(os.path.isfile(os.path.join(d, ".claude", "agents", "reels-cutter.md")))

    def test_test_runs_each_suite_command(self):
        r = wf("test", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        for path in ("kit/youtube-edit/scripts", "reels/skill/reels/scripts", "explainer/skill/explainer/scripts"):
            self.assertRegex(r.stdout, r"%s.*python3? -m unittest discover -s tests -t \." % re.escape(path))

    def test_handoff_routes_by_profile(self):
        self.assertIn("explainer/skill/explainer/scripts/handoff.py --project videos/p", wf("handoff", "videos/p", "--profile", "explainer", "--dry-run").stdout)
        self.assertIn("reels-handoff.py --project videos/p", wf("handoff", "videos/p", "--profile", "reels", "--dry-run").stdout)
        lf = wf("handoff", "videos/p", "--profile", "longform", "--dry-run", "--", "--section", "videos/p/01").stdout
        self.assertIn("reels-handoff.py --project videos/p --format 16x9 --section videos/p/01", lf)

    def test_longform_handoff_reads_its_sections(self):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        with open(os.path.join(d, "sections.json"), "w", encoding="utf-8") as f:
            f.write('[{"part": "01-intro", "flat_start": 0, "flat_end": 60, "duration": 60}, {"part": "02-main"}]')
        out = wf("handoff", d, "--profile", "longform", "--dry-run").stdout
        self.assertIn("--section %s/01-intro --section %s/02-main" % (d, d), out)

    def test_gates_run_the_stage_scripts(self):
        out = wf("gates", "videos/p", "--profile", "explainer", "--stage", "E1", "--dry-run").stdout
        self.assertIn("script-check.py --script videos/p/script.json --report videos/p/SCRIPT.md", out)
        for prof in ("reels", "longform"):   # the kept cut is in source time: the source's transcript, not the flat cut's
            out = wf("gates", "videos/p", "--profile", prof, "--stage", "wording", "--dry-run").stdout
            self.assertIn("wording.py --transcript videos/p/transcript-raw.json --kept videos/p/cut-list.json", out)
        out = wf("gates", "videos/p", "--profile", "reels", "--stage", "H1", "--dry-run").stdout
        self.assertIn("handoff-check.py --edit videos/p/edit --profile reels", out)

    def test_render_says_opt_in(self):
        r = wf("render", "videos/p", "--profile", "explainer", "--dry-run")
        self.assertIn("opt-in", r.stdout)
        self.assertIn("render", r.stdout)

    def test_render_uses_the_one_pinned_hyperframes(self):
        # a bare `npx hyperframes` takes whatever is newest and stops on a machine that has another version cached: the
        # render, and the hand-off's layer renders, run the one version the kit pins (HYPERFRAMES_CMD overrides it)
        sys.path.insert(0, os.path.join(ROOT, "kit", "youtube-edit", "scripts"))
        import handoff_lib as H
        env = dict(os.environ)
        env.pop("HYPERFRAMES_CMD", None)
        cmd = [sys.executable, os.path.join(ROOT, "wf.py"), "render", "videos/p", "--profile", "explainer", "--dry-run"]
        self.assertRegex(H.HYPERFRAMES, r"^\d+\.\d+\.\d+$")
        self.assertIn("npx --yes hyperframes@%s render videos/p/public" % H.HYPERFRAMES, subprocess.run(cmd, capture_output=True, text=True, env=env).stdout)
        self.assertIn("hf-local render videos/p/public", subprocess.run(cmd, capture_output=True, text=True, env=dict(env, HYPERFRAMES_CMD="hf-local")).stdout)
        with open(os.path.join(ROOT, "kit", "youtube-edit", "scripts", "render-layers.py"), encoding="utf-8") as f:
            self.assertIn("default=H.hf_cmd()", f.read())

    def test_test_covers_the_docs_suite_and_uses_this_python(self):
        r = wf("test", "--dry-run")
        self.assertRegex(r.stdout, r"\(in Editing-Workflow\) .* -m unittest discover -s tests -t \.")
        self.assertIn(sys.executable + " -m unittest", r.stdout)       # never a bare python3: Windows calls it python
        self.assertNotRegex(wf("gates", "videos/p", "--profile", "explainer", "--stage", "E1", "--dry-run").stdout, r"(?m)^python3 ")

    def suite(self, files):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        os.makedirs(os.path.join(d, "tests"))
        open(os.path.join(d, "tests", "__init__.py"), "w").close()
        for name, body in files.items():
            with open(os.path.join(d, "tests", name), "w") as f:
                f.write(body)
        return d

    def test_a_skipped_check_is_named_and_strict_fails_on_it(self):
        # a suite that says OK while its browser checks skipped has not checked the layout: say so, and fail when asked
        d = self.suite({"test_a.py": "import unittest\nclass A(unittest.TestCase):\n    def test_ok(self):\n        pass\n"
                                     "    def test_needs_chrome(self):\n        self.skipTest('needs Chrome and the vendor folder')\n",
                        "test_b.py": "import unittest\nclass B(unittest.TestCase):\n    def test_ok(self):\n        pass\n"})
        r = wf("test", "--suite-dir", d)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("3 tests, 0 failed, 1 skipped", r.stdout)
        self.assertIn("NOT CHECKED (1): needs Chrome and the vendor folder", r.stdout)
        r = wf("test", "--suite-dir", d, "--strict")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("--strict", r.stdout)

    def test_a_failing_module_fails_the_run_and_shows_why(self):
        d = self.suite({"test_a.py": "import unittest\nclass A(unittest.TestCase):\n    def test_bad(self):\n        self.assertEqual(1, 2, 'one is not two')\n",
                        "test_b.py": "import nosuchmodule\n"})
        for jobs in ("1", "3"):
            r = wf("test", "--suite-dir", d, "--jobs", jobs)
            self.assertNotEqual(r.returncode, 0)
            self.assertIn("one is not two", r.stdout)
            self.assertIn("nosuchmodule", r.stdout)            # a file that cannot even load is a failure, shown
            self.assertIn("2 failed", r.stdout)

    def test_unknown_profile_is_named(self):
        r = wf("install", "podcast", "--dry-run")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("podcast", r.stdout + r.stderr)
        self.assertNotIn("Traceback", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
