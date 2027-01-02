"""What the scales say about work and fun (concept, section 9)."""

from enum import StrEnum
from typing import NamedTuple

from quest_board.config import BalanceSettings


class BalanceState(StrEnum):
    EVEN = "balance.even"
    WORK_HEAVY = "balance.work_heavy"
    FUN_HEAVY = "balance.fun_heavy"
    EMPTY = "balance.empty"


class Weights(NamedTuple):
    """The points on both sides. They get less with time."""

    work: float
    fun: float

    def fun_share(self, settings: BalanceSettings) -> float:
        """From 0 (only work) to 1 (only fun)."""
        return (self.fun + settings.prior) / (self.work + self.fun + 2 * settings.prior)

    def state(self, settings: BalanceSettings) -> BalanceState:
        if self.work + self.fun < settings.empty_points:
            return BalanceState.EMPTY
        share = self.fun_share(settings)
        if share < settings.target - settings.zone:
            return BalanceState.WORK_HEAVY
        if share > settings.target + settings.zone:
            return BalanceState.FUN_HEAVY
        return BalanceState.EVEN

    def tilt(self, settings: BalanceSettings) -> float:
        """From -1 (only work) to 1 (only fun), 0 is exactly on target."""
        target = settings.target
        off = self.fun_share(settings) - target
        return off / (1 - target if off > 0 else target)
