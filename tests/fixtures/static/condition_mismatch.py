from logiclock.decorators import logic_lock


@logic_lock(
    "r1",
    conditions=["user.is_premium", "cart.total > 999"],
)
def apply_rule(user, cart):
    if user.is_premium:
        if cart.total > 100:
            return "ok"
    return "no"
