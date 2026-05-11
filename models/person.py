from dataclasses import dataclass
from datetime import date
from typing import NamedTuple


class SalaryGrowthParams(NamedTuple):
    early_career_years: int = 10
    early_career_growth: float = 0.06
    mid_career_growth: float = 0.04
    late_career_growth: float = 0.02


@dataclass
class Person:
    age: int
    birth_date: date
    salary: float
    savings: float
    pension_accrual_rate: float
    current_pension: float
    residence_years: int
    career_stage: str = "mid_career"
    growth_params: SalaryGrowthParams = SalaryGrowthParams()

    def get_salary_at_age(self, target_age: int) -> float:
        years_worked = target_age - self.age
        if years_worked <= 0:
            return self.salary

        params = self.growth_params
        early_years = min(years_worked, params.early_career_years)
        remaining_years = years_worked - early_years

        salary = self.salary
        salary *= (1 + params.early_career_growth) ** early_years

        if remaining_years > 0:
            mid_years = min(remaining_years, 10)
            salary *= (1 + params.mid_career_growth) ** mid_years
            remaining_years -= mid_years

        if remaining_years > 0:
            salary *= (1 + params.late_career_growth) ** remaining_years

        return salary

    def get_jaarruimte(self, aow_franchise: float, factor_a: float) -> float:
        bruto_inkomen = self.salary
        jaarruimte = 0.30 * (bruto_inkomen - aow_franchise) - factor_a
        return max(jaarruimte, 0.0)
