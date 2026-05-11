from dataclasses import dataclass, field

from utils import (
    TAX_BRACKETS_2026_PRE_AOW,
    TAX_BRACKETS_2026_POST_AOW,
    ZVW_RATE,
    BOX3_EXEMPTION_2026,
    BOX3_RATE,
    BOX3_FICTITIOUS_RETURN_CASH,
    BOX3_FICTITIOUS_RETURN_INVESTMENTS,
    EIGENWONINGFORFAIT_RATE_2026,
    HRA_CAP_RATE_2026,
    KELE_LIJFRENTE_AFKOOP_2026,
    REVISIERENTE_PENALTY,
)


@dataclass
class TaxBracketConfig:
    brackets: list[tuple[float, float]]
    indexation_base: float = 1.0

    def get_tax(self, income: float, index_factor: float = 1.0) -> float:
        tax = 0.0
        previous_limit = 0.0

        for limit, rate in self.brackets:
            if income <= previous_limit:
                break
            taxable_in_bracket = min(income, limit) - previous_limit
            if taxable_in_bracket > 0:
                tax += taxable_in_bracket * rate
            previous_limit = limit

        return tax

    def apply_heffingskorting(
        self, tax: float, income: float, credit_type: str, index_factor: float = 1.0
    ) -> float:
        match credit_type:
            case "algemeen":
                credit = 3_940 * index_factor
                if income > 98_069:
                    credit = max(0, credit - (income - 98_069) * 0.1195)
                return max(0, credit)
            case "arbeids":
                credit = 5_389 * index_factor
                if income > 26_071:
                    credit = min(credit, 1.65 * (income - 26_071))
                if income > 129_170:
                    credit = max(0, credit - (income - 129_170) * 0.15)
                return max(0, credit)
            case "ouderen":
                credit = 2_207 * index_factor
                if income > 46_604:
                    credit = max(0, credit - (income - 46_604) * 0.14)
                return max(0, credit)
        return 0.0


@dataclass
class DutchTaxCalculator:
    is_post_aow: bool = False
    has_partner: bool = False
    eigenwoningforfait_rate: float = EIGENWONINGFORFAIT_RATE_2026
    hra_cap_rate: float = HRA_CAP_RATE_2026

    _pre_aow_brackets: TaxBracketConfig = field(
        default_factory=lambda: TaxBracketConfig(list(TAX_BRACKETS_2026_PRE_AOW))
    )
    _post_aow_brackets: TaxBracketConfig = field(
        default_factory=lambda: TaxBracketConfig(list(TAX_BRACKETS_2026_POST_AOW))
    )

    def calculate_box1_tax(
        self,
        income: float,
        index_factor: float = 1.0,
        deductions: float = 0.0,
        algemeen_credit: float = 0.0,
        arbeids_credit: float = 0.0,
        ouderen_credit: float = 0.0,
    ) -> float:
        taxable = max(0, income - deductions)

        if self.is_post_aow:
            gross_tax = self._post_aow_brackets.get_tax(taxable, index_factor)
        else:
            gross_tax = self._pre_aow_brackets.get_tax(taxable, index_factor)

        net_tax = gross_tax
        net_tax -= algemeen_credit
        if not self.is_post_aow:
            net_tax -= arbeids_credit
        net_tax -= ouderen_credit

        return max(0, net_tax)

    def calculate_zvw(self, income: float) -> float:
        return income * ZVW_RATE

    def calculate_box3_tax(
        self,
        cash: float,
        investments: float,
        exemption: float = BOX3_EXEMPTION_2026,
    ) -> float:
        total = cash + investments
        taxable = max(0.0, total - exemption)
        if taxable == 0.0:
            return 0.0
        weighted_return = (
            cash * BOX3_FICTITIOUS_RETURN_CASH
            + investments * BOX3_FICTITIOUS_RETURN_INVESTMENTS
        ) / total
        tax = taxable * weighted_return * BOX3_RATE
        return tax

    def calculate_eigenwoningforfait(self, woz: float) -> float:
        return woz * self.eigenwoningforfait_rate

    def calculate_hra_cap(self, interest_deduction: float) -> float:
        return min(interest_deduction * self.hra_cap_rate, interest_deduction)

    def calculate_lijfrente_afkoop(
        self, pot_value: float, years_to_aow: int
    ) -> tuple[float, float]:
        if pot_value <= KELE_LIJFRENTE_AFKOOP_2026:
            return (pot_value, 0.0)

        revisierente = pot_value * REVISIERENTE_PENALTY
        box1_tax = pot_value * 0.4950
        total_tax = revisierente + box1_tax

        return (pot_value - total_tax, total_tax)

    def calculate_tijdelijke_lijfrente_cap(
        self, pot_value: float, duration_years: int
    ) -> float:
        if duration_years < 5:
            return 0.0
        annual_cap = pot_value / duration_years
        return min(annual_cap, 27_192.0)

    def calculate_levenslange_lijfrente_min_duration(
        self, start_age: int, aow_age: int
    ) -> int:
        years_early = aow_age - start_age
        return max(20 + years_early, 20)
