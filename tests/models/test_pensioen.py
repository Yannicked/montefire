from models.pensioen import PensioenProduct, PensioenTracker
class TestPensioenProduct:
    def test_accrued_capital_pre_retirement(self):
        p = PensioenProduct(
            current_balance=200_000,
            accrual_rate=0.025,
            expected_indexation=0.80,
            retirement_age=67,
        )
        result = p.get_accrued_capital_at_age(age=55, salary=75_000)
        assert result > 200_000

    def test_accrued_capital_post_retirement(self):
        p = PensioenProduct(current_balance=200_000, retirement_age=67)
        result = p.get_accrued_capital_at_age(age=67, salary=75_000)
        assert result == 200_000

    def test_bedrag_ineens(self):
        p = PensioenProduct(bedrag_ineens_rate=0.10)
        result = p.get_bedrag_ineens(500_000)
        assert result == 50_000

    def test_bedrag_ineens_capped_at_capital(self):
        p = PensioenProduct(bedrag_ineens_rate=0.10)
        result = p.get_bedrag_ineens(100_000)
        assert result == 10_000

    def test_simulate_to_retirement(self):
        p = PensioenProduct(
            current_balance=100_000,
            accrual_rate=0.025,
            expected_indexation=0.80,
            retirement_age=67,
        )
        result = p.simulate_to_retirement(
            current_age=55, salary_at_retirement=75_000, years=12
        )
        assert result > 100_000

    def test_jaarruimte(self):
        p = PensioenProduct(factor_a_per_year=5_000)
        space = p.get_jaarruimte(bruto_inkomen=75_000)
        assert space >= 0




class TestPensioenTracker:
    def test_add_and_total(self):
        t = PensioenTracker()
        t.add_product(PensioenProduct(current_balance=200_000))
        assert t.get_total_balance() == 200_000

    def test_total_factor_a(self):
        t = PensioenTracker()
        t.add_product(PensioenProduct(factor_a_per_year=5_000))
        assert t.get_total_factor_a() == 5_000
