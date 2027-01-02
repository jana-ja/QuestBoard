from typing import Self

from pydantic import BaseModel, Field

from quest_board.config import BalanceSettings
from quest_board.db.models import SideType
from quest_board.domain.balance import BalanceState, Weights


class BalanceResponse(BaseModel):
    state: BalanceState
    tilt: float = Field(ge=-1, le=1)  # below 0 the side of work is heavier
    # How full the pans are
    work: float = Field(ge=0, le=1)
    fun: float = Field(ge=0, le=1)
    board_helps: bool  # today it offers more of what is missing

    @classmethod
    def of(
        cls,
        weights: Weights,
        offers: dict[SideType, int],
        settings: BalanceSettings,
    ) -> Self:
        state = weights.state(settings)
        more_fun = offers.get(SideType.FUN, 0) - offers.get(SideType.WORK, 0)
        return cls(
            state=state,
            tilt=weights.tilt(settings),
            work=min(1, weights.work / settings.full_points),
            fun=min(1, weights.fun / settings.full_points),
            board_helps=(state is BalanceState.WORK_HEAVY and more_fun > 0)
            or (state is BalanceState.FUN_HEAVY and more_fun < 0),
        )
