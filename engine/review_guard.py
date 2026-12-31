"""Display-only dual-review guard; it never changes work-order state."""
ROLES = ("review_falsifier", "review_attack_validator")


def may_surface_done(reviews):
    """Accept a role-to-verdict mapping only when both distinct roles PASS."""
    if not isinstance(reviews, dict):
        return False
    return all(reviews.get(role) == "PASS" for role in ROLES)


def can_verify(work_order, reviews):
    """Validate review records; conflicting, malformed, missing, or failed records deny."""
    if not isinstance(reviews, (list, tuple)):
        return False
    seen = {role: [] for role in ROLES}
    for item in reviews:
        if not isinstance(item, dict):
            return False
        role = item.get("role")
        if role in seen:
            verdict = item.get("result")
            if verdict != "PASS":
                return False
            seen[role].append(verdict)
    return all(values and set(values) == {"PASS"} for values in seen.values())
