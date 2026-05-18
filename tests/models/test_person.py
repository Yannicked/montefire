from models.person import Person
from datetime import date

class TestPerson:
    def test_salary_growth(self):
        p = Person(
            age=30,
            birth_date=date(1994, 1, 1),
            salary=50_000,
            savings=10_000,
            pension_accrual_rate=0.025,
            current_pension=0,
            residence_years=15,
        )
        assert p.get_salary_at_age(30) == 50_000
        assert p.get_salary_at_age(40) > 50_000

    def test_jaarruimte(self):
        p = Person(
            age=30,
            birth_date=date(1994, 1, 1),
            salary=75_000,
            savings=10_000,
            pension_accrual_rate=0.025,
            current_pension=0,
            residence_years=15,
        )
        space = p.get_jaarruimte(aow_franchise=17_500, factor_a=5_000)
        assert space >= 0

    def test_jaarruimte_zero_when_factor_a_exceeds_room(self):
        p = Person(
            age=40,
            birth_date=date(1984, 1, 1),
            salary=50_000,
            savings=10_000,
            pension_accrual_rate=0.025,
            current_pension=0,
            residence_years=25,
        )
        assert p.get_jaarruimte(aow_franchise=17_500, factor_a=100_000) == 0.0
