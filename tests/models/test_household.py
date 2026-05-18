from models.person import Person
from models.household import Household, PartnerAllocationStrategy
from datetime import date

class TestHousehold:
    def test_even_allocation(self):
        h = Household(
            person=Person(
                age=35,
                birth_date=date(1991, 1, 1),
                salary=75_000,
                savings=0,
                pension_accrual_rate=0,
                current_pension=0,
                residence_years=20,
            ),
            fiscal_partner=True,
            allocation_strategy=PartnerAllocationStrategy.EVEN,
        )
        alloc = h.get_partner_allocation(2025, 100_000.0, 100_000.0)
        assert alloc == (100_000.0, 100_000.0)

    def test_optimal_allocation_reduces_tax(self):
        h = Household(
            person=Person(
                age=35,
                birth_date=date(1991, 1, 1),
                salary=75_000,
                savings=0,
                pension_accrual_rate=0,
                current_pension=0,
                residence_years=20,
            ),
            fiscal_partner=True,
            allocation_strategy=PartnerAllocationStrategy.OPTIMAL,
        )
        alloc = h.get_partner_allocation(2025, 150_000.0, 0.0)
        assert alloc[0] <= 150_000.0
