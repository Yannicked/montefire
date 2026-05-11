from dataclasses import dataclass
from typing import ClassVar

from utils import AOW_AGE_TABLE


@dataclass
class AOWCalculator:
    birth_year: int
    residence_years: int
    aow_benefit_single: float = 15_000.0
    aow_benefit_partner: float = 21_500.0
    indexation_rate: float = 0.02

    _aow_age_table: ClassVar[dict[int, tuple[int, int]]] = AOW_AGE_TABLE

    @property
    def aow_age(self) -> tuple[int, int]:
        year = self.birth_year
        if year in self._aow_age_table:
            return self._aow_age_table[year]
        if year >= 1963:
            return (67, 3)
        return (67, 0)

    @property
    def aow_age_months(self) -> int:
        years, months = self.aow_age
        return years * 12 + months

    @property
    def accrual_rate(self) -> float:
        accrued = min(self.residence_years, 50)
        return accrued * 0.02

    @property
    def max_residence_years(self) -> int:
        return 50

    def get_accrued_aow_at_age(self, age: int) -> float:
        benefit = (
            self.aow_benefit_single
            if self.residence_years < 50
            else self.aow_benefit_partner
        )
        current_accrual = min(self.residence_years, 50) * 0.02
        return benefit * current_accrual

    def get_aow_at_age(
        self,
        age: int,
        partner_age: int | None = None,
        has_partner: bool = False,
        index_from_age: int | None = None,
    ) -> float:
        years, months = self.aow_age
        if age < years:
            return 0.0

        benefit = self.aow_benefit_partner if has_partner else self.aow_benefit_single
        accrual = min(self.residence_years, 50) * 0.02

        base_year = index_from_age if index_from_age is not None else years
        years_of_indexation = max(0, age - base_year)
        indexed_benefit = benefit * (1 + self.indexation_rate) ** years_of_indexation

        return indexed_benefit * accrual


@dataclass
class PartnerGapCalculator:
    older_aow: AOWCalculator
    younger_aow: AOWCalculator

    def calculate_dual_aow_income(
        self,
        current_year: int,
        older_age: int,
        younger_age: int,
        household_has_partner: bool,
    ) -> tuple[float, float]:
        older_income = self.older_aow.get_aow_at_age(older_age, has_partner=True)

        younger_income = 0.0
        if younger_age >= self.younger_aow.aow_age_months / 12:
            younger_income = self.younger_aow.get_aow_at_age(
                younger_age, has_partner=True
            )

        return (older_income, younger_income)

    def get_partner_gap_years(self) -> int:
        older_age_months = self.older_aow.aow_age_months
        younger_age_months = self.younger_aow.aow_age_months
        gap_months = younger_age_months - older_age_months
        return gap_months // 12
