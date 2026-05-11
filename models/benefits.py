from dataclasses import dataclass, field


@dataclass
class ZorgtoeslagEligibility:
    min_age: int = 18
    dtc_threshold: float = 26_331.0
    insured_in_nl: bool = True

    def get_monthly_premium(self, age: int) -> float:
        if age < self.min_age:
            return 0.0
        return 150.0 * 12

    def get_income_threshold(
        self, is_partner: bool = False, has_children: bool = False
    ) -> float:
        threshold = self.dtc_threshold
        if is_partner:
            threshold += 10_000.0
        if has_children:
            threshold += 5_000.0
        return threshold

    def is_eligible(
        self,
        taxable_income: float,
        is_partner: bool = False,
        has_children: bool = False,
    ) -> bool:
        threshold = self.get_income_threshold(is_partner, has_children)
        return taxable_income < threshold

    def calculate_subsidy(
        self,
        taxable_income: float,
        is_partner: bool = False,
        has_children: bool = False,
        premium: float = 1_800.0,
    ) -> float:
        if not self.is_eligible(taxable_income, is_partner, has_children):
            return 0.0

        threshold = self.get_income_threshold(is_partner, has_children)
        income_above_threshold = max(0.0, taxable_income - threshold)

        if income_above_threshold > 40_000:
            return 0.0
        elif income_above_threshold > 25_000:
            return max(0.0, premium * 0.25)
        elif income_above_threshold > 10_000:
            return max(0.0, premium * 0.50)
        else:
            return max(0.0, premium * 0.75)


@dataclass
class HuurtoeslagEligibility:
    min_age: int = 18
    rent_threshold: float = 900.0
    max_combination_income: float = 38_000.0

    def is_eligible(
        self,
        age: int,
        rent: float,
        taxable_income: float,
        is_partner: bool = False,
        has_children: bool = False,
    ) -> bool:
        if age < self.min_age:
            return False
        if rent > self.rent_threshold * 1.5:
            return False
        if taxable_income > self.max_combination_income * 1.5:
            return False
        if is_partner and taxable_income > 50_000:
            return False
        return True

    def calculate_subsidy(
        self,
        rent: float,
        taxable_income: float,
        is_partner: bool = False,
        has_children: bool = False,
        wealth: float = 0.0,
    ) -> float:
        if not self.is_eligible(18, rent, taxable_income, is_partner, has_children):
            return 0.0

        if wealth > 25_000 and not is_partner:
            return 0.0
        if wealth > 50_000 and is_partner:
            return 0.0

        income_score = min(taxable_income / 30_000, 1.0)
        rent_score = min(rent / 700, 1.0)
        base_subsidy = 200.0 * (1.0 - income_score) * (1.0 - rent_score)
        return max(0.0, base_subsidy)


@dataclass
class ToeslagenCalculator:
    zorg: ZorgtoeslagEligibility = field(default_factory=ZorgtoeslagEligibility)
    huur: HuurtoeslagEligibility = field(default_factory=HuurtoeslagEligibility)

    def get_zorgtoeslag(
        self,
        age: int,
        taxable_income: float,
        is_partner: bool = False,
        has_children: bool = False,
        premium: float = 1_800.0,
    ) -> float:
        return self.zorg.calculate_subsidy(
            taxable_income, is_partner, has_children, premium
        )

    def get_huurtoeslag(
        self,
        age: int,
        rent: float,
        taxable_income: float,
        is_partner: bool = False,
        has_children: bool = False,
        wealth: float = 0.0,
    ) -> float:
        return self.huur.calculate_subsidy(
            rent, taxable_income, is_partner, has_children, wealth
        )

    def get_total_subsidy(
        self,
        age: int,
        taxable_income: float,
        rent: float,
        is_partner: bool = False,
        has_children: bool = False,
        wealth: float = 0.0,
        zorg_premium: float = 1_800.0,
    ) -> float:
        zorg = self.get_zorgtoeslag(
            age, taxable_income, is_partner, has_children, zorg_premium
        )
        huur = self.get_huurtoeslag(
            age, rent, taxable_income, is_partner, has_children, wealth
        )
        return zorg + huur
