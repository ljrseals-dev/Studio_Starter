import json, unittest
from engine.profiles import PROFILES, load
from engine.review_guard import ROLES, can_verify
from engine import facade

class P(unittest.TestCase):
    def test_shape(self):
        for p in PROFILES:
            self.assertEqual(set(p["review_roles_required"]), set(ROLES))
            self.assertTrue(p["safety_class"] and p["license"])
            self.assertIn(p["repo_status"], {"PINNED", "UNRESOLVED"})
            for s in p["scope_allow_list"]:
                self.assertFalse(any(x in s for x in ("*", "..", "/", "~", ":")), s)
    def test_config_in_sync(self):
        with open(facade.Path(__file__).parents[1] / "config" / "engine.json") as f:
            self.assertEqual(json.load(f)["profiles"], PROFILES)
    def test_fail_beats_pass(self):
        ok = [{"role": r, "result": "PASS"} for r in ROLES]
        self.assertTrue(can_verify({}, ok))
        self.assertFalse(can_verify({}, ok[:1]))
        self.assertFalse(can_verify({}, ok + [{"role": ROLES[0], "result": "FAIL"}]))
    def test_coding_unresolved(self):
        with self.assertRaises(ValueError): load("coding")
