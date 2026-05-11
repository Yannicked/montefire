Configuration Guide
===================

PensioenCalc is configured through a single ``config.yaml`` file. This guide explains every option in detail, with particular attention to the string choices that control *how* the simulator models your situation.

The file is organized into sections. You don't need to fill in every section — all have sensible defaults — but understanding these choices helps you model your situation accurately.

person
------

Your personal details and career situation.

``age``
    Your current age in years.

``salary``
    Your current gross annual salary in EUR. This drives jaarruimte calculations and tax brackets.

``savings``
    Your current liquid savings (bank accounts, beleggingsrekening) excluding pension capital. In EUR.

``pension_accrual_rate``
    Your employer's pension accrual rate per year. Typical values are 1-2.5% depending on your pension fund. For example, 0.02 means 2% of your pensionable salary accrues as pension capital each year.

``current_pension``
    Your accumulated pension capital to date. This appears on your Uniform Pensioenoverzicht (UPO) as the current value of your pension pots.

``residence_years``
    Total years you've lived in the Netherlands between ages 15 and your AOW age. This determines your AOW entitlement — each year accrues 2% of the full state pension.

``career_stage``
    Your current career phase: ``"early"``, ``"mid"``, or ``"late"``. This affects salary growth modeling.

household
---------

If you have a partner, this section captures household-level details.

``partner_age``
    Your partner's current age in years. Important for modeling the partner gap in AOW.

``fiscal_partner``
    Whether your partner is a fiscal partner (fiscaal partner). This affects Box 3 allocation, hypotheekrenteaftrek optimization, and toeslagen calculations. Set to ``true`` if you're married or have a registered partnership.

``allocation_strategy``
    How Box 3 assets are allocated between partners for tax optimization:

    - ``"optimal"`` — The simulator finds the allocation that minimizes total Box 3 tax. It assigns more assets to the partner with the lower effective tax rate. This is the default and recommended setting.
    - ``"even"`` — Splits assets 50/50 regardless of individual amounts.
    - ``"primary"`` — Keeps assets with their original owner (no optimization).

``children``
    Number of children. Currently affects Huurtoeslag and Zorgtoeslag eligibility thresholds.

income_growth
-------------

Career salary progression. The simulator models three phases with different growth rates.

``early_career_years``
    How many years to model in the early career phase before switching to mid-career growth.

``early_career_growth``, ``mid_career_growth``, ``late_career_growth``
    Annual salary growth rates for each phase. Early career typically sees 4-8% annual increases as you gain experience. Mid-career slows to 2-4%. Late career may be flat or grow only 1-2%.

pension
-------

Your employer's pillar 2 occupational pension.

``factor_a_per_year``
    Your annual Factor A value in EUR. This appears on your UPO and represents the pension capital you've accrued that year. It's deducted from your jaarruimte calculation.

``aow_franchise``
    The AOW franchise — the portion of your salary that is excluded from pension accrual because it's already covered by AOW. Typically around €15,000-18,000. Your pension fund sets this.

``expected_indexation``
    Expected annual pension indexation rate as a decimal. Pension funds in the Netherlands only index for inflation if their dekkingsgraad (coverage ratio) is sufficient. A value of 0.8 means you expect 80% of inflation to be passed through — so 2% inflation becomes 1.6% actual increases. Set to 1.0 for full inflation protection, or lower (e.g., 0.0) if your fund has historically not indexed.

``accrual_rate``
    Your pension fund's accrual rate. This is the percentage of your pensionable salary (salary minus AOW franchise) that accrues as pension each year. Typically 1.75-2.5%.

lijfrente
---------

Voluntary pillar 3 annuity products. These are bank or insurance products with tax advantages: contributions are deductible, growth is tax-free, and payouts are taxed at favorable post-retirement rates.

``current_balance``
    Your current lijfrente account balance in EUR.

``contribution_per_year``
    Annual contribution you plan to make. This is capped by your jaarruimte plus any unused reserveringsruimte from the past 10 years.

``reserveringsruimte``
    Reserved contribution space carried forward from unused jaarruimte over the past 10 years. You can use this for extra lump-sum contributions.

``payout_option``
    How you want to receive the money in retirement:

    - ``"tijdelijk"`` — A temporary annuity starting at your AOW age, lasting at least 5 years. Annual payments are capped (€27,192 in 2026). If your pot is large relative to the cap, the duration extends automatically to keep payments within legal limits.
    - ``"levenslang"`` — A lifetime annuity. Minimum duration is 20 years minus the number of years before your AOW age. No annual cap.

``growth_rate``
    Expected annual return on your lijfrente balance as a decimal. The lijfrente pot grows from now until payout start age using this rate (compounded annually). Defaults to the value of ``investments.stock_return_mean`` if not specified. Typical values are 5-7% depending on your investment choices within the lijfrente product.

``payout_start_age``
    Age at which lijfrente payouts begin.

``payout_duration``
    For ``"tijdelijk"``, the planned duration in years. For ``"levenslang"``, the minimum duration (must be at least 20 years minus years until AOW).

aow
---

Dutch state pension (Algemene Ouderdomswet).

``birth_year``
    Your birth year. This determines your AOW age — for example, born in 1990 means AOW at age 67y3m.

``residence_years``
    Years of residence in the Netherlands between ages 15 and your AOW age. At 2% accrual per year, 35 years of residence gives you 70% of the full AOW benefit.

house
-----

Your primary residence and mortgage. This affects your taxable income (eigenwoningforfait, hypotheekrenteaftrek) and your net worth picture.

``mortgage``
    Current outstanding mortgage balance in EUR.

``woz``
    The WOZ (Waarde Onroerende Zaken) assessed value of your home. The municipality sets this annually.

``origination_year``
    Year the mortgage was originated. This matters because Dutch tax law only allows mortgage interest deduction for 30 years from origination. The simulator tracks remaining deductible years automatically.

``interest_rate``
    Your mortgage interest rate as a decimal (e.g., 0.035 for 3.5%).

``remaining_term``
    Remaining mortgage term in years.

``amortization``
    Your mortgage repayment schedule type:

    - ``"annuitair"`` — Annuity mortgage. Fixed monthly payment (interest + principal). Early on, most goes to interest; later most goes to principal. Monthly payment stays constant.
    - ``"lineair"`` — Linear mortgage. Fixed principal repayment each month, so total payment decreases over time as less interest accrues on the declining balance.
    - ``"aflossingsvrij"`` — Interest-only. Principal is not repaid during the term. This does *not* qualify for hypotheekrenteaftrek under current Dutch law (post-2013), but is sometimes used for investment properties or short-term financing.

``eigenwoningforfait_rate``
    The imputed rental value rate added to your Box 1 income. For 2026, this is 0.35% (0.0035) for homes valued under €1.33M. This partially offsets your mortgage interest deduction.

``hra_max_deduction_rate``
    The maximum tax rate at which you can deduct mortgage interest. Under Dutch law, this is capped at the 37.48% bracket rate (2026), not your top marginal rate. Set this to 0.3748 unless you're in a specific situation where a different rate applies.

investments
-----------

Your investment portfolio outside of pension and lijfrente.

``current_balance``
    Your current investment portfolio balance in EUR (excludes pension and lijfrente).

``stock_allocation``
    Fraction of your portfolio invested in equities (stocks) as a decimal. The remainder goes to bonds. So 0.7 means 70% stocks, 30% bonds. Lower values reduce risk but also expected returns.

``fund``
    The fund type you invest through. Currently this is informational for tracking purposes; it doesn't change calculations. Options: ``"meesman_world"`` (Meesman World Index, EUR unhedged MSCI World), ``"degiro_free"`` (degiro free ETFs), ``"brand_new"``.

``hedged``
    Whether your equity fund is currency-hedged. Meesman, for example, is unhedged — so you bear EUR/USD and EUR/other-currency variance. Set to ``true`` if your fund hedges currencies back to EUR.

``stock_return_mean``, ``stock_return_vol``
    Expected annual equity return and volatility (standard deviation) as decimals. For example, 0.07 and 0.18 means 7% expected return with 18% standard deviation. Historical MSCI World EUR unhedged has been roughly 7% nominal / 4.5% real with 15-18% volatility.

``bond_return_mean``, ``bond_vol``
    Expected annual bond return and volatility. EUR aggregate bonds have historically returned about 2-3% nominal with 5-6% volatility.

``stock_bond_correlation``
    Correlation between equity and bond returns. Historically around 0 but regime-dependent. Negative correlation provides diversification benefit. Typical values are -0.2 to 0.3.

simulation
----------

Monte Carlo engine settings.

``mode``
    Simulation mode:

    - ``"stochastic"`` — Monte Carlo with random returns based on your specified distribution.
    - ``"historical"`` — FIRECalc-style historical simulation testing every possible rolling window.
    - ``"both"`` — Runs both and shows results side by side.

``n_iterations``
    Number of Monte Carlo iterations. 10,000 is the default and provides stable results for success rates. More iterations reduce noise but take longer.

``return_distribution``
    Return distribution for stochastic mode:

    - ``"lognormal"`` — Standard lognormal returns. Good for most planning purposes.
    - ``"student_t"`` — Fat-tailed distribution. More realistic for extreme events.
    - ``"bootstrap"`` — Resamples from historical patterns.

``stock_bond_correlation``, ``stock_inflation_correlation``
    Override correlations for the stochastic simulation. The inflation correlation is typically negative (equities tend to do poorly when inflation spikes).

``box3_exemption``
    Box 3 tax exemption threshold in EUR. For 2026: €59,357 per person (€118,714 for fiscal partners).

``box3_rate``
    Box 3 tax rate as a decimal. For 2026: 36%.

``fictitious_return_investments``, ``fictitious_return_cash``
    Fictitious returns used to calculate Box 3 tax under the current system. For 2026: 6% on investments, 1.28% on cash/savings. Note the Netherlands is transitioning to taxing actual gains starting 2028.

``historical_start_year``
    Start year for historical simulation. Earlier years provide more data but markets were different.

retirement
----------

Your planned retirement phase.

``retirement_age``
    The age at which you plan to stop working and start the retirement simulation.

``life_expectancy``
    Assumed life expectancy for the simulation. This determines how many years of retirement to model. The Dutch CBS averages for 67-year-olds are around 87-90 for men, 89-92 for women. Setting 92-95 gives a reasonable safety margin.

``target_spending``
    Your target annual spending in retirement in EUR. This is the *base* spending amount; depending on your ``spending_model``, actual spending may vary.

``spending_model``
    How your spending adjusts during retirement:

    - ``"fixed"`` — Fixed real spending (adjusted for inflation). You spend the same purchasing power every year. Simple but unrealistic — it doesn't adapt to market conditions or portfolio performance.
    - ``"geometric"`` — Spending grows with inflation each year regardless of portfolio. Similar to the "fixed" model but with explicit inflation indexing.
    - ``"guardrails"`` — Dynamic spending that adjusts based on portfolio performance. If your portfolio grows large, spending increases (up to a ceiling). If it shrinks, spending decreases (down to a floor). This is the most realistic model and helps protect against sequence-of-returns risk.

guardrails
^^^^^^^^^^

When ``spending_model`` is ``"guardrails"``, these parameters control the spending bands:

``floor``
    Minimum spending as a fraction of the target. Default 0.8 means spending won't drop below 80% of target.

``ceiling``
    Maximum spending as a fraction of the target. Default 1.2 means spending won't rise above 120% of target.

``max_change``
    Maximum year-over-year spending change. Default 0.1 means spending can only increase or decrease by 10% per year, even if the guardrails suggest more.

``target_portfolio_pct``
    The "safe withdrawal rate" implicit in your target spending. Default 0.04 means 4% of the current portfolio value per year. The guardrails use this to calculate the floor and ceiling spending amounts dynamically.

success_metric
--------------

How the simulator judges whether your plan succeeded.

``primary``
    Which metric to highlight as the primary success criterion:

    - ``"strict"`` — Portfolio ends with > €0.
    - ``"bequest"`` — Portfolio ends ≥ your bequest target.
    - ``"cvar"`` — Focuses on the CVaR shortfall metric.

``bequest_target``
    Target amount you want to leave as inheritance in EUR. Set to 0 if you plan to spend everything.

``cvar_level``
    The percentile level for CVaR calculation. Default 0.05 means "average shortfall in the worst 5% of scenarios."

scenarios
---------

Run multiple retirement scenarios side by side.

``results_dir``
    Directory path for exporting results. If set, the simulator writes CSV and JSON output files. Created automatically if it doesn't exist.

``compare``
    A list of scenario configurations to compare. Each scenario can override:

    - ``name`` — A descriptive label shown in the comparison table.
    - ``retirement_age`` — Retirement age for this scenario.
    - ``target_spending`` — Annual spending in EUR.
    - ``spending_model`` — Spending model to use.

Example: comparing retiring at 62, 65, and 67::

    scenarios:
      results_dir: "./output"
      compare:
        - name: "retire_62"
          retirement_age: 62
        - name: "retire_65"
          retirement_age: 65
        - name: "retire_67"
          retirement_age: 67

Putting It All Together
----------------------

A realistic configuration for a 35-year-old earning €75,000 who wants to retire at 62 might look like:

.. code-block:: yaml

    person:
      age: 35
      salary: 75000
      savings: 50000
      pension_accrual_rate: 0.025
      current_pension: 100000
      residence_years: 30
      career_stage: "mid"

    household:
      partner_age: 34
      fiscal_partner: true
      allocation_strategy: "optimal"
      children: 0

    income_growth:
      early_career_years: 10
      early_career_growth: 0.06
      mid_career_growth: 0.04
      late_career_growth: 0.02

    pension:
      factor_a_per_year: 5000
      aow_franchise: 17500
      expected_indexation: 0.80
      accrual_rate: 0.025

    lijfrente:
      current_balance: 25000
      contribution_per_year: 5000
      reserveringsruimte: 50000
      payout_option: "tijdelijk"
      payout_start_age: 67
      payout_duration: 10

    aow:
      birth_year: 1990
      residence_years: 30

    investments:
      current_balance: 300000
      stock_allocation: 0.70
      stock_return_mean: 0.07
      stock_return_vol: 0.15
      bond_return_mean: 0.03
      bond_vol: 0.05
      stock_bond_correlation: 0.0

    simulation:
      mode: both
      n_iterations: 10000
      return_distribution: "lognormal"

    retirement:
      retirement_age: 62
      life_expectancy: 92
      target_spending: 25000
      spending_model: guardrails
      guardrails:
        floor: 0.80
        ceiling: 1.20
        max_change: 0.10

    success_metric:
      primary: strict
      bequest_target: 0
      cvar_level: 0.05

    scenarios:
      results_dir: "./output"
      compare:
        - name: "retire_62"
          retirement_age: 62
        - name: "retire_65"
          retirement_age: 65
        - name: "retire_67"
          retirement_age: 67