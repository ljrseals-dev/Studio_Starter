ROLES = ("review_falsifier", "review_attack_validator")

def may_surface_done(reviews):
    """reviews: {role: verdict}. Display gate only; it never sets VERIFIED."""
    return all(reviews.get(role) == "PASS" for role in ROLES)
