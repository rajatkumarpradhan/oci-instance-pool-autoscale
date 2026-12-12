import json
import unittest

from scaling import policy_auditor as auditor

GOOD = {
    "pool": {"min_size": 2, "max_size": 10, "initial_size": 2, "boot_seconds": 240},
    "policy": {"cool_down_seconds": 300, "rules": [
        {"metric": "CPU_UTILIZATION", "operator": "GT", "threshold": 70, "action": "CHANGE_COUNT_BY", "value": 1},
        {"metric": "CPU_UTILIZATION", "operator": "LT", "threshold": 20, "action": "CHANGE_COUNT_BY", "value": -1},
    ]},
}


def good():
    return json.loads(json.dumps(GOOD))


class TestHandle(unittest.TestCase):
    def test_invalid_json(self):
        self.assertEqual(auditor.handle("{")["error"], "invalid JSON")

    def test_non_object(self):
        self.assertEqual(auditor.handle("1")["error"], "document must be a JSON object")

    def test_good_passes(self):
        out = auditor.handle(json.dumps(GOOD))
        self.assertTrue(out["ok"])
        self.assertEqual(out["verdict"], "pass")
        self.assertEqual(out["findings"], [])


class TestPool(unittest.TestCase):
    def test_min_zero(self):
        doc = good()
        doc["pool"]["min_size"] = 0
        self.assertTrue(any("at least 1" in f for f in auditor.audit_document(doc)))

    def test_max_not_above_min(self):
        doc = good()
        doc["pool"]["max_size"] = 2
        self.assertTrue(any("greater than min_size" in f for f in auditor.audit_document(doc)))

    def test_initial_outside_bounds(self):
        doc = good()
        doc["pool"]["initial_size"] = 20
        self.assertTrue(any("between min_size and max_size" in f for f in auditor.audit_document(doc)))

    def test_size_not_a_number(self):
        doc = good()
        doc["pool"]["boot_seconds"] = "4 minutes"
        self.assertTrue(any("boot_seconds" in f for f in auditor.audit_document(doc)))

    def test_pool_not_object(self):
        doc = good()
        doc["pool"] = []
        self.assertIn("pool must be a JSON object", auditor.audit_document(doc))


class TestPolicy(unittest.TestCase):
    def test_cooldown_shorter_than_boot(self):
        doc = good()
        doc["policy"]["cool_down_seconds"] = 60
        self.assertTrue(any("shorter than boot_seconds" in f for f in auditor.audit_document(doc)))

    def test_cooldown_not_positive(self):
        doc = good()
        doc["policy"]["cool_down_seconds"] = 0
        self.assertTrue(any("cool_down_seconds" in f for f in auditor.audit_document(doc)))

    def test_no_rules(self):
        doc = good()
        doc["policy"]["rules"] = []
        self.assertIn("rules must be a non-empty JSON array", auditor.audit_document(doc))

    def test_missing_scale_in(self):
        doc = good()
        doc["policy"]["rules"] = doc["policy"]["rules"][:1]
        self.assertTrue(any("no scale-in rule" in f for f in auditor.audit_document(doc)))

    def test_missing_scale_out(self):
        doc = good()
        doc["policy"]["rules"] = doc["policy"]["rules"][1:]
        self.assertTrue(any("no scale-out rule" in f for f in auditor.audit_document(doc)))

    def test_bad_operator(self):
        doc = good()
        doc["policy"]["rules"][0]["operator"] = "MORE"
        self.assertTrue(any("operator" in f for f in auditor.audit_document(doc)))

    def test_step_too_large(self):
        doc = good()
        doc["policy"]["rules"][0]["value"] = 9
        self.assertTrue(any("more than half of max_size" in f for f in auditor.audit_document(doc)))

    def test_zero_step(self):
        doc = good()
        doc["policy"]["rules"][0]["value"] = 0
        self.assertTrue(any("non-zero whole number" in f for f in auditor.audit_document(doc)))

    def test_threshold_not_a_number(self):
        doc = good()
        doc["policy"]["rules"][0]["threshold"] = "high"
        self.assertTrue(any("threshold must be a number" in f for f in auditor.audit_document(doc)))

    def test_rule_not_object(self):
        doc = good()
        doc["policy"]["rules"] = ["scale up"]
        self.assertTrue(any("every rule must be a JSON object" in f for f in auditor.audit_document(doc)))

    def test_policy_not_object(self):
        doc = good()
        doc["policy"] = "auto"
        self.assertIn("policy must be a JSON object", auditor.audit_document(doc))


if __name__ == "__main__":
    unittest.main()
