from dataclasses import dataclass
from typing import Literal

from utils import EIGENWONINGFORFAIT_RATE_2026, HRA_CAP_RATE_2026


@dataclass
class House:
    mortgage: float = 0.0
    woz: float = 0.0
    origination_year: int = 2015
    interest_rate: float = 0.035
    remaining_term: int = 30
    amortization: Literal["annuitair", "lineair", "aflossingsvrij"] = "annuitair"
    eigenwoningforfait_rate: float = EIGENWONINGFORFAIT_RATE_2026
    hra_cap_rate: float = HRA_CAP_RATE_2026

    def get_eigenwoningforfait(self) -> float:
        return self.woz * self.eigenwoningforfait_rate

    def get_annuity_payment(self) -> float:
        if (
            self.amortization != "annuitair"
            or self.mortgage <= 0
            or self.remaining_term <= 0
        ):
            return 0.0
        r = self.interest_rate / 12
        n = self.remaining_term * 12
        if r == 0:
            return self.mortgage / n
        payment = self.mortgage * (r * (1 + r) ** n) / ((1 + r) ** n - 1)
        return payment * 12

    def get_linear_payment(self) -> float:
        if self.amortization != "lineair" or self.remaining_term <= 0:
            return 0.0
        return (self.mortgage / self.remaining_term) + self.get_remaining_interest()

    def get_remaining_interest(self) -> float:
        return self.mortgage * self.interest_rate

    def get_hra_cap(self, interest_paid: float) -> float:
        capped_rate = min(self.hra_cap_rate, self.interest_rate)
        return min(interest_paid * capped_rate, interest_paid * self.hra_cap_rate)

    def get_amortization_schedule(self, years: int = 30) -> list[float]:
        schedule = []
        balance = self.mortgage
        for year in range(years):
            if self.amortization == "aflossingsvrij":
                schedule.append(0.0)
                continue
            annual_principal = balance / max(self.remaining_term - year, 1)
            if self.amortization == "annuitair":
                annuity = self.get_annuity_payment()
                interest = balance * self.interest_rate
                principal = annuity - interest
            else:
                principal = annual_principal
            balance = max(balance - principal, 0)
            schedule.append(principal)
        return schedule

    def get_remaining_hra_years(self, current_year: int) -> int:
        max_years = 30
        years_elapsed = current_year - self.origination_year
        remaining = max_years - years_elapsed
        return max(remaining, 0)

    def apply_bijleenregeling(
        self, equity_from_sale: float, new_mortgage: float
    ) -> float:
        new_mortgage_after_bijleen = new_mortgage - equity_from_sale
        return max(new_mortgage_after_bijleen, 0.0)

    def get_net_equity(self, current_year: int) -> float:
        principal_paid = sum(
            self.get_amortization_schedule(current_year - self.origination_year)
        )
        remaining = max(self.mortgage - principal_paid, 0)
        return self.woz - remaining


@dataclass
class MortgageAmortization:
    principal: float
    interest_rate: float
    term_months: int
    payment_type: Literal["annuitair", "lineair"] = "annuitair"

    def monthly_payment(self) -> float:
        if self.payment_type != "annuitair":
            return self.principal / self.term_months
        r = self.interest_rate / 12
        n = self.term_months
        if r == 0:
            return self.principal / n
        return self.principal * (r * (1 + r) ** n) / ((1 + r) ** n - 1)

    def get_schedule(self) -> list[tuple[float, float, float]]:
        balance = self.principal
        schedule = []
        for _ in range(self.term_months):
            interest = balance * (self.interest_rate / 12)
            if self.payment_type == "annuitair":
                principal = self.monthly_payment() - interest
            else:
                principal = self.principal / self.term_months
            balance = max(balance - principal, 0)
            schedule.append((interest, principal, balance))
        return schedule
