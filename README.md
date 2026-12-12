# oci-instance-pool-autoscale

**OCI instance pool autoscaling** in Terraform: a pool pinned to one placement, an autoscaling configuration with a scale-out and a scale-in rule, a cooldown that respects instance boot time, and a dependency-free Python auditor that checks an autoscaling document before it is applied.

Code and local tests only. Nothing here is deployed.

## Deployment status

**Not deployed. No instance pool or autoscaling configuration in this repository exists in any tenancy.**

- The Terraform is formatted, initialized with `-backend=false`, validated, and exercised with `terraform test` against a **mocked provider** (`mock_provider "oci"`). Mocked applies prove the wiring and the assertions, not that a live tenancy accepts the shape or the image.
- This module takes an existing `instance_configuration_id`. It does not create the instance configuration, because the shape, image, and boot volume belong to whoever owns the tenancy. Supply your own and pass its OCID.
- Instances cost money per hour. A pool of 2 to 10 instances left running is a real bill, so nothing here has been applied.
- The Python tests run offline on hand-written JSON. `scaling/sample_scaling.json` is a **simulated** document, not an OCI export.
- CI runs the same offline checks. Green CI means the code formats, validates and passes its tests. It does not mean a pool exists.

## What it builds

```
terraform/
  modules/pool/           oci_core_instance_pool + oci_autoscaling_auto_scaling_configuration
  environments/dev/       wires the module, tfvars example, terraform test
scaling/
  policy_auditor.py       autoscaling document checker (stdlib only)
  sample_scaling.json     simulated sample input
tests/
  test_policy_auditor.py
  test_hcl_hygiene.py
```

### The scaling setup

| Setting | Value | Reason |
| --- | --- | --- |
| pool `size` | `min_size` (2) | Start at the floor, let the policy add capacity |
| capacity `min` / `max` | 2 / 10 | A hard ceiling, so a bad rule cannot run away |
| `cool_down_in_seconds` | 300 | Longer than a 240 second boot, so the pool does not stack scale events |
| scale-out rule | CPU > 70% for the metric window, `CHANGE_COUNT_BY 1` | Add one instance, not five |
| scale-in rule | CPU < 20%, `CHANGE_COUNT_BY -1` | Give capacity back, so you are not paying for the peak |
| placement | one availability domain, one subnet | Simplest correct placement; add a second configuration for HA |

The step size of 1 against a max of 10 is deliberate: a step bigger than half the ceiling means one alarm can double the pool before anyone looks.

### The auditor

```bash
python3 scaling/policy_auditor.py < scaling/sample_scaling.json
```

It flags:

- `min_size` of 0 (the pool can disappear), `max_size` not above `min_size`, an `initial_size` outside the bounds.
- a cooldown shorter than `boot_seconds`, which is the classic flapping bug: the pool scales again before the new instances are serving.
- no scale-out rule, or no scale-in rule.
- an operator outside `GT`/`GTE`/`LT`/`LTE`.
- a step larger than half of `max_size`, or a step of zero.
- non-numeric thresholds and sizes.

Output is `{"ok": ..., "verdict": "pass"|"fail", "findings": [...]}`.

## Tests

```bash
python3 -m unittest discover -s tests -v          # 29 tests
terraform fmt -check -recursive terraform
terraform -chdir=terraform/environments/dev init -backend=false
terraform -chdir=terraform/environments/dev validate
terraform -chdir=terraform/environments/dev test    # 2 runs, 8 assertions
```

- `test_policy_auditor.py` (19 tests): a clean document passes; each guardrail trips on a broken one; invalid JSON and non-object input are rejected.
- `test_hcl_hygiene.py` (10 tests): no real OCIDs or key material, no `terraform.tfvars`, module files present, pool and autoscaling configuration both created, the pool is placed on a subnet, the cooldown is set, the environment wires the module, the workflow exists, and the module's defaults pass the auditor.
- `tests/architecture.tftest.hcl`: pool starts at the floor, capacity bounds reach the policy, two rules, autoscaling enabled, cooldown 300, one placement, and the autoscaling resource is the instance pool.

## Using it for real (not done here)

1. Create or pick an instance configuration, with a shape and image you are allowed to spend on.
2. Set the floor from your steady state, not from your peak.
3. Watch one scale-out and one scale-in in a non-production pool before trusting the thresholds.
4. Check the cooldown against real boot time. If instances take 6 minutes to serve traffic, a 5 minute cooldown will thrash.

## License

MIT.
