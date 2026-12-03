from dataclasses import dataclass


class BudgetExceededError(ValueError):
    """Raised when an LLM request would exceed its configured token budget."""


@dataclass
class TokenBudget:
    limit: int
    spent: int = 0

    def __post_init__(self) -> None:
        if type(self.limit) is not int or self.limit < 1:
            raise ValueError("Token budget limit must be positive")
        if type(self.spent) is not int or self.spent < 0 or self.spent > self.limit:
            raise ValueError("Token budget spent must be between zero and the limit")

    @property
    def remaining(self) -> int:
        return self.limit - self.spent

    def consume(self, tokens: int) -> None:
        if type(tokens) is not int or tokens < 0:
            raise ValueError("Token count must be a non-negative integer")
        if tokens > self.remaining:
            raise BudgetExceededError(
                f"Request needs {tokens} tokens but only {self.remaining} remain"
            )
        self.spent += tokens
