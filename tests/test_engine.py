import unittest
from engine import facade, review_guard, profiles
import cli

class T(unittest.TestCase):
    def test_routing(self):
        for n in ("maggots", "studio", "paperweight"):
            self.assertEqual(facade.plan(n, "g", ".")[0], "apple-cider-run")
        self.assertEqual(facade.plan("northstar", "g", ".")[0], "apple-cider-northstar")
        with self.assertRaises(ValueError): profiles.load("x")
    def test_dry_run_launches_nothing(self):
        def boom(*a, **k): raise AssertionError("launched")
        self.assertNotIn("--allow-exec", facade.run("maggots", "g", ".", runner=boom))
    def test_flag_injection(self):
        with self.assertRaises(ValueError): facade.plan("maggots", "--allow-exec", ".")
    def test_one_pass_rejected(self):
        self.assertFalse(review_guard.may_surface_done({"review_falsifier": "PASS"}))
        self.assertTrue(review_guard.may_surface_done(dict.fromkeys(review_guard.ROLES, "PASS")))
    def test_gaps(self):
        self.assertEqual(cli.main(["review", "WO-1"]), 2)

    def test_review_guard_rejects_malformed_and_conflicting_records(self):
        good = [
            {"role": "review_falsifier", "result": "PASS"},
            {"role": "review_attack_validator", "result": "PASS"},
        ]
        self.assertTrue(review_guard.can_verify({}, good))
        self.assertFalse(review_guard.can_verify({}, good + [
            {"role": "review_falsifier", "result": "FAIL"}
        ]))
        self.assertFalse(review_guard.can_verify({}, good + [None]))
        self.assertFalse(review_guard.can_verify({}, None))
        self.assertFalse(review_guard.may_surface_done(None))
