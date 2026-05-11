from dataclasses import dataclass, field
from enum import Enum
from typing import Literal

from utils import (
    JAARRUIMTE_FACTOR,
    AOW_FRANCHISE_2026,
    BRUTO_INKOMEN_CAP,
    KELE_LIJFRENTE_AFKOOP_2026,
    REVISIERENTE_PENALTY,
    TIJDELIJKE_CAP_2026,
)


class LijfrenteType(Enum):
    VERZEKERING = "verzekering"
    BANCAIR = "bancair"
    KOOPSOMPQLIS = "koopsompolis"


class PayoutOption(Enum):
    TIJDELIJKE = "tijdelijk"
    LEVENSLANG = "levenslang"
    AFKOOP = "afkoop"


@dataclass
class LijfrenteProduct:
    product_type: LijfrenteType = LijfrenteType.BANCAIR
    current_balance: float = 0.0
    contribution_per_year: float = 0.0
    growth_rate: float = 0.07
    payout_option: PayoutOption = PayoutOption.LEVENSLANG
    payout_start_age: int = 67
    payout_duration: int = 20
    reserveringsruimte: float = 0.0
    payout_type: Literal["tijdelijk", "levenslang", "afkoop"] = "levenslang"

    @property
    def totale_lijfrenteruimte(
        self,
        bruto_inkomen: float = 0.0,
        factor_a: float = 0.0,
        aow_franchise: float = AOW_FRANCHISE_2026,
    ) -> float:
        capped_income = min(bruto_inkomen, BRUTO_INKOMEN_CAP)
        jaarruimte = max(
            JAARRUIMTE_FACTOR * (capped_income - aow_franchise) - factor_a, 0.0
        )
        return jaarruimte + self.reserveringsruimte

    def simulate_growth(self, years: int) -> float:
        balance = self.current_balance
        for _ in range(years):
            balance = balance * (1 + self.growth_rate) + self.contribution_per_year
        return balance

    def get_payout(self, pot_value: float, aow_age: int) -> tuple[float, float]:
        match self.payout_option:
            case PayoutOption.TIJDELIJKE:
                duration = max(self.payout_duration, 5)
                if pot_value / duration > TIJDELIJKE_CAP_2026:
                    duration = int(pot_value / TIJDELIJKE_CAP_2026)
                annual = min(pot_value / duration, TIJDELIJKE_CAP_2026)
                return (annual, duration)
            case PayoutOption.LEVENSLANG:
                duration = max(20 + max(0, aow_age - self.payout_start_age), 20)
                annual = pot_value / duration
                return (annual, duration)
            case PayoutOption.AFKOOP:
                if pot_value <= KELE_LIJFRENTE_AFKOOP_2026:
                    return (pot_value, 0.0)
                revisierente = pot_value * REVISIERENTE_PENALTY
                box1_tax = pot_value * 0.4950
                net = pot_value - revisierente - box1_tax
                return (net, 0.0)

    def get_afkoop_tax(self, pot_value: float) -> tuple[float, float]:
        if pot_value <= KELE_LIJFRENTE_AFKOOP_2026:
            return (0.0, 0.0)
        revisierente = pot_value * REVISIERENTE_PENALTY
        box1_tax = pot_value * 0.4950
        return (revisierente + box1_tax, revisierente)

    def get_min_duration_for_cap(self, pot_value: float, annual_target: float) -> int:
        if annual_target <= 0:
            return 20
        raw_duration = pot_value / annual_target
        legal_min = 5
        return max(int(raw_duration) + 1, legal_min)


@dataclass
class LijfrenteTracker:
    products: list[LijfrenteProduct] = field(default_factory=list)
    current_year: int = 2026
    indexation_rate: float = 0.02

    def add_product(self, product: LijfrenteProduct) -> None:
        self.products.append(product)

    def get_total_balance(self) -> float:
        return sum(p.current_balance for p in self.products)

    def get_total_reserveringsruimte(self) -> float:
        return sum(p.reserveringsruimte for p in self.products)

    def contribute(self, amount: float) -> None:
        if not self.products:
            self.products.append(LijfrenteProduct())
        self.products[0].current_balance += amount

    def get_combined_payout(self, aow_age: int) -> tuple[float, float]:
        total_annual = 0.0
        total_duration = 0
        for p in self.products:
            annual, duration = p.get_payout(p.current_balance, aow_age)
            total_annual += annual
            total_duration = max(total_duration, duration)
        return (total_annual, total_duration)

    def get_income_at_age(self, age: int, aow_age: int) -> float:
        annual, _ = self.get_combined_payout(aow_age)
        return annual if age >= self.products[0].payout_start_age else 0.0
