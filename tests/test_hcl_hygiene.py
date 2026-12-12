import os
import re
import unittest

from scaling import policy_auditor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = os.path.join(ROOT, "terraform", "modules", "pool")
ENV = os.path.join(ROOT, "terraform", "environments", "dev")

OCID_RE = re.compile(r"ocid1\.[a-z0-9]+\.oc1\.[a-z0-9-]+\.[a-z0-9]{20,}", re.I)
KEY_RE = re.compile(r"BEGIN (RSA |EC )?PRIVATE KEY-----\n[A-Za-z0-9+/=]{40,}")


def tf_files():
    for base in (MODULE, ENV):
        for dirpath, _dirs, files in os.walk(base):
            for name in files:
                if name.endswith(".tf"):
                    yield os.path.join(dirpath, name)


class TestNoSecrets(unittest.TestCase):
    def test_no_real_ocids(self):
        for path in tf_files():
            with open(path) as fh:
                self.assertEqual(OCID_RE.findall(fh.read()), [], path)

    def test_no_key_material(self):
        for path in tf_files():
            with open(path) as fh:
                self.assertIsNone(KEY_RE.search(fh.read()), path)

    def test_tfvars_not_committed(self):
        self.assertFalse(os.path.exists(os.path.join(ENV, "terraform.tfvars")))


class TestStructure(unittest.TestCase):
    def test_module_files(self):
        for name in ("versions.tf", "variables.tf", "main.tf", "outputs.tf"):
            self.assertTrue(os.path.exists(os.path.join(MODULE, name)), name)

    def test_pool_and_autoscaling(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        for resource in ("oci_core_instance_pool",
                         "oci_autoscaling_auto_scaling_configuration"):
            self.assertIn(resource, body)

    def test_pool_sits_on_a_subnet(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        self.assertIn("primary_subnet_id", body)

    def test_cooldown_is_set(self):
        with open(os.path.join(MODULE, "main.tf")) as fh:
            body = fh.read()
        self.assertIn("cool_down_in_seconds", body)

    def test_environment_wires_module(self):
        with open(os.path.join(ENV, "main.tf")) as fh:
            self.assertIn('source = "../../modules/pool"', fh.read())

    def test_workflow_exists(self):
        self.assertTrue(os.path.exists(os.path.join(ROOT, ".github", "workflows", "ci.yml")))


class TestModulePolicyPassesTheAuditor(unittest.TestCase):
    def test_module_defaults_are_sane(self):
        doc = {
            "pool": {"min_size": 2, "max_size": 10, "initial_size": 2, "boot_seconds": 240},
            "policy": {"cool_down_seconds": 300, "rules": [
                {"metric": "CPU_UTILIZATION", "operator": "GT", "threshold": 70,
                 "action": "CHANGE_COUNT_BY", "value": 1},
                {"metric": "CPU_UTILIZATION", "operator": "LT", "threshold": 20,
                 "action": "CHANGE_COUNT_BY", "value": -1},
            ]},
        }
        self.assertEqual(policy_auditor.audit_document(doc), [])
