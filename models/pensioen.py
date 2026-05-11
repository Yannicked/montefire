from dataclasses import dataclass

from utils import AOW_FRANCHISE_2026


@dataclass
class PensioenProduct:
    current_balance: float = 0.0
    accrual_rate: float = 0.025
    factor_a_per_year: float = 0.0
    retirement_age: int = 67
    expected_indexation: float = 0.80
    bedrag_ineens_rate: float = 0.10

    def get_accrued_capital_at_age(self, age: int, salary: float) -> float:
        if age < self.retirement_age:
            years_remaining = self.retirement_age - age
            future_accrual = salary * self.accrual_rate * years_remaining
            indexed_future = future_accrual * (
                (1 + self.expected_indexation * 0.02) ** years_remaining
            )
            return self.current_balance + indexed_future
        return self.current_balance

    def get_bedrag_ineens(self, capital_at_retirement: float) -> float:
        return min(
            capital_at_retirement * self.bedrag_ineens_rate, capital_at_retirement
        )

    def simulate_to_retirement(
        self,
        current_age: int,
        salary_at_retirement: float,
        years: int,
    ) -> float:
        balance = self.current_balance
        for year in range(years):
            balance += balance * self.expected_indexation * 0.02
            balance += salary_at_retirement * self.accrual_rate
        return balance

    def get_jaarruimte(self, bruto_inkomen: float) -> float:
        capped = min(bruto_inkomen, 137_000.0)
        return max(0.30 * (capped - AOW_FRANCHISE_2026) - self.factor_a_per_year, 0.0)


@dataclass
class PensioenTracker:
    products: list[PensioenProduct] | None = None

    def __post_init__(self):
        if self.products is None:
            self.products = []

    def add_product(self, product: PensioenProduct) -> None:
        self.products.append(product)

    def get_total_balance(self) -> float:
        return sum(p.current_balance for p in self.products)

    def get_total_factor_a(self) -> float:
        return sum(p.factor_a_per_year for p in self.products)

    def get_annual_pension_income(self, capital: float, start_age: int) -> float:
        duration = (
            20 + max(0, self.products[0].retirement_age - start_age)
            if self.products
            else 20
        )
        return capital / duration if capital > 0 else 0.0
