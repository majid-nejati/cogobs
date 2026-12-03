import pytest

from cogobs.l2.budget import BudgetExceededError, TokenBudget


def test_token_budget_tracks_remaining_capacity():
    budget = TokenBudget(limit=10)

    budget.consume(4)

    assert budget.spent == 4
    assert budget.remaining == 6


def test_token_budget_rejects_overrun_without_charging():
    budget = TokenBudget(limit=5)

    with pytest.raises(BudgetExceededError, match="only 5 remain"):
        budget.consume(6)

    assert budget.spent == 0
