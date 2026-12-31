ROLES = ("review_falsifier", "review_attack_validator")

def may_surface_done(reviews):
    """reviews: {role: verdict}. Display gate only; it never sets VERIFIED."""
    return all(reviews.get(role) == "PASS" for role in ROLES)

def can_verify(work_order, reviews):
    """True only if both roles reported and none of their results is other than PASS."""
    seen = {r: [x.get("result") for x in reviews if x.get("role") == r] for r in ROLES}
    return all(v and set(v) == {"PASS"} for v in seen.values())
