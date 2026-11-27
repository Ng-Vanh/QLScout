from __future__ import annotations

from typing import Optional


class BudgetExceeded(Exception):
    pass


class IterationBudget(BudgetExceeded):
    """The share of the current iteration is spent; the search continues with the next iteration."""


class BudgetLedger:
    def __init__(self, cq, budget: int, reserve: int, iter_min: int):
        self.cq = cq
        self.limit = budget + cq.runs  # absolute run count at which this run stops
        self.reserve = reserve
        self.iter_min = iter_min
        self.soft: Optional[int] = None
        self.spent: dict = {}  # family -> runs
        self._mark: Optional[tuple] = None

    # ------------------------------------------------------------ limits
    def left(self, verifying: bool = False) -> int:
        return max(self.limit - (0 if verifying else self.reserve) - self.cq.runs, 0)

    def check(self, verifying: bool = False) -> None:
        if self.cq.runs >= self.limit - (0 if verifying else self.reserve):
            raise BudgetExceeded(f"budget of {self.limit} CodeQL evaluations used ({self.reserve} reserved for verification)")
        if not verifying and self.soft is not None and self.cq.runs >= self.soft:
            raise IterationBudget(f"iteration share used (run {self.cq.runs})")

    def share(self, iters_left: int) -> int:
        return max(self.iter_min, self.left() // max(iters_left, 1))

    def begin_iteration(self, iters_left: int) -> int:
        s = self.share(iters_left)
        self.soft = self.cq.runs + s
        return s

    def end_iteration(self) -> None:
        self.soft = None

    # ------------------------------------------------------------ accounting
    def start(self, family: str) -> None:
        self._mark = (family, self.cq.runs)

    def stop(self) -> int:
        if not self._mark:
            return 0
        fam, r0 = self._mark
        self._mark = None
        n = self.cq.runs - r0
        self.spent[fam] = self.spent.get(fam, 0) + n
        return n

    def state(self) -> dict:
        return {"spent": dict(self.spent)}

    def restore(self, st: dict) -> None:
        self.spent = dict((st or {}).get("spent", {}))
