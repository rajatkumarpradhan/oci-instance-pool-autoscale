"""Autoscaling policy auditor (dependency-free).

Checks an instance pool autoscaling document before it is applied: a real floor
and ceiling, a cooldown that is not shorter than the time an instance takes to
boot, a scale-in rule as well as a scale-out rule, and a step size that cannot
double the pool in one jump.

Offline arithmetic only; it does not call OCI.

Input shape:

  {"pool": {"min_size": 2, "max_size": 10, "initial_size": 2, "boot_seconds": 240},
   "policy": {"cool_down_seconds": 300,
              "rules": [{"metric": "CPU_UTILIZATION", "operator": "GT", "threshold": 70,
                         "action": "CHANGE_COUNT_BY", "value": 1},
                        {"metric": "CPU_UTILIZATION", "operator": "LT", "threshold": 20,
                         "action": "CHANGE_COUNT_BY", "value": -1}]}}

NOTE: the bundled sample is simulated, hand-written data, not an OCI export.
"""

import json
import sys

VALID_OPERATORS = ("GT", "GTE", "LT", "LTE")
SCALE_OUT = ("GT", "GTE")
SCALE_IN = ("LT", "LTE")
MAX_STEP_FRACTION = 0.5


def validate_pool(pool):
    """Return problems with the pool sizing block."""
    if not isinstance(pool, dict):
        return ["pool must be a JSON object"]
    problems = []
    sizes = {}
    for key in ("min_size", "max_size", "initial_size", "boot_seconds"):
        value = pool.get(key)
        if isinstance(value, bool) or not isinstance(value, int) or value < 0:
            problems.append("%s must be a non-negative whole number" % key)
        else:
            sizes[key] = value
    if "min_size" in sizes and "max_size" in sizes:
        if sizes["min_size"] < 1:
            problems.append("min_size must be at least 1, otherwise the pool can go to zero")
        if sizes["max_size"] <= sizes["min_size"]:
            problems.append("max_size must be greater than min_size")
    if "initial_size" in sizes and "min_size" in sizes and "max_size" in sizes:
        if not sizes["min_size"] <= sizes["initial_size"] <= sizes["max_size"]:
            problems.append("initial_size must sit between min_size and max_size")
    return problems


def validate_policy(policy, pool):
    """Return problems with the autoscaling policy block."""
    if not isinstance(policy, dict):
        return ["policy must be a JSON object"]
    problems = []
    cooldown = policy.get("cool_down_seconds")
    boot = pool.get("boot_seconds") if isinstance(pool, dict) else None
    if isinstance(cooldown, bool) or not isinstance(cooldown, int) or cooldown <= 0:
        problems.append("cool_down_seconds must be a positive whole number")
    elif isinstance(boot, int) and cooldown < boot:
        problems.append(
            "cool_down_seconds (%d) is shorter than boot_seconds (%d): the pool will scale again before the new instances are serving"
            % (cooldown, boot)
        )
    rules = policy.get("rules")
    if not isinstance(rules, list) or not rules:
        return problems + ["rules must be a non-empty JSON array"]
    has_out = False
    has_in = False
    max_size = pool.get("max_size") if isinstance(pool, dict) else None
    for rule in rules:
        if not isinstance(rule, dict):
            problems.append("every rule must be a JSON object")
            continue
        operator = rule.get("operator")
        if operator not in VALID_OPERATORS:
            problems.append("rule operator %r must be one of %s" % (operator, VALID_OPERATORS))
        elif operator in SCALE_OUT:
            has_out = True
        elif operator in SCALE_IN:
            has_in = True
        threshold = rule.get("threshold")
        if isinstance(threshold, bool) or not isinstance(threshold, (int, float)):
            problems.append("rule threshold must be a number")
        value = rule.get("value")
        if isinstance(value, bool) or not isinstance(value, int) or value == 0:
            problems.append("rule value must be a non-zero whole number")
        elif isinstance(max_size, int) and abs(value) > max(1, int(max_size * MAX_STEP_FRACTION)):
            problems.append(
                "rule step %d is more than half of max_size (%d): one alarm could double the pool"
                % (value, max_size)
            )
    if not has_out:
        problems.append("no scale-out rule: the pool can only shrink")
    if not has_in:
        problems.append("no scale-in rule: the pool can only grow, so you pay for the peak")
    return problems


def audit_document(doc):
    """Audit a parsed autoscaling document and return a list of findings."""
    findings = []
    pool = doc.get("pool", {})
    findings.extend(validate_pool(pool))
    findings.extend(validate_policy(doc.get("policy", {}), pool))
    return findings


def handle(raw):
    """Entry point: raw JSON document -> result dict."""
    try:
        doc = json.loads(raw)
    except (TypeError, ValueError):
        return {"ok": False, "error": "invalid JSON"}
    if not isinstance(doc, dict):
        return {"ok": False, "error": "document must be a JSON object"}
    findings = audit_document(doc)
    return {"ok": True, "verdict": "pass" if not findings else "fail", "findings": findings}


if __name__ == "__main__":
    print(json.dumps(handle(sys.stdin.read()), indent=2, sort_keys=True))
