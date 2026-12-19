"""Contract verification fixture."""

from logiclock.decorators import logic_lock


@logic_lock(
    "withdraw",
    requires=["amount > 0", "balance >= amount"],
    ensures=["result >= 0"],
)
def withdraw(balance: int, amount: int) -> int:
    return balance - amount
