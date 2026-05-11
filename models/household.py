from dataclasses import dataclass, field
from enum import Enum

from .person import Person


class PartnerAllocationStrategy(Enum):
    OPTIMAL = "optimal"
    EVEN = "even"
    PRIMARY = "primary"


@dataclass
class Household:
    person: Person
    partner: Person | None = None
    fiscal_partner: bool = False
    allocation_strategy: PartnerAllocationStrategy = PartnerAllocationStrategy.OPTIMAL
    children: int = 0
    partner_allocation_cache: dict[int, tuple[float, float]] = field(
        default_factory=dict
    )

    @property
    def combined_income(self) -> bool:
        return self.partner is not None

    @property
    def partner_age_gap(self) -> int:
        if self.partner is None:
            return 0
        return self.person.age - self.partner.age

    def get_partner_allocation(
        self, year: int, box3_assets_person: float, box3_assets_partner: float
    ) -> tuple[float, float]:
        if not self.fiscal_partner or self.partner is None:
            return (box3_assets_person, box3_assets_partner)

        if year in self.partner_allocation_cache:
            return self.partner_allocation_cache[year]

        result = self._calculate_optimal_allocation(
            year, box3_assets_person, box3_assets_partner
        )
        self.partner_allocation_cache[year] = result
        return result

    def _calculate_optimal_allocation(
        self, year: int, box3_person: float, box3_partner: float
    ) -> tuple[float, float]:
        match self.allocation_strategy:
            case PartnerAllocationStrategy.EVEN:
                total = box3_person + box3_partner
                half = total / 2
                return (half, half)
            case PartnerAllocationStrategy.PRIMARY:
                return (box3_person, box3_partner)
            case PartnerAllocationStrategy.OPTIMAL:
                return self._optimize_allocation(box3_person, box3_partner)

    def _optimize_allocation(
        self, box3_person: float, box3_partner: float
    ) -> tuple[float, float]:
        exemption = 59_357
        total = box3_person + box3_partner

        if total <= exemption:
            return (box3_person, box3_partner)

        combined_exemption = exemption * 2
        if total <= combined_exemption:
            return (box3_person, box3_partner)

        person_taxable = max(box3_person - exemption, 0)
        partner_taxable = max(box3_partner - exemption, 0)

        person_rate = 0.36 * (
            person_taxable / (person_taxable + partner_taxable + 0.001)
        )
        partner_rate = 0.36 * (
            partner_taxable / (person_taxable + partner_taxable + 0.001)
        )

        if person_rate > partner_rate:
            person_share = min(
                box3_person, combined_exemption + (total - combined_exemption) * 0.6
            )
        else:
            person_share = min(
                box3_person, combined_exemption + (total - combined_exemption) * 0.4
            )

        return (person_share, total - person_share)
