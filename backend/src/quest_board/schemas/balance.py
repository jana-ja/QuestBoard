from typing import Self

from pydantic import BaseModel, Field

from quest_board.config import BalanceSettings
from quest_board.domain.balance import BalanceState, Weights


class BalanceResponse(BaseModel):
    state: BalanceState
    tilt: float = Field(ge=-1, le=1)  # below 0 the side of work is heavier
    # How full the pans are
    work: float = Field(ge=0, le=1)
    fun: float = Field(ge=0, le=1)

    @classmethod
    def of(cls, weights: Weights, settings: BalanceSettings) -> Self:
        return cls(
            state=weights.state(settings),
            tilt=weights.tilt(settings),
            work=min(1, weights.work / settings.full_points),
            fun=min(1, weights.fun / settings.full_points),
        )
