# Dutch Pension Early Retirement Calculator

## Overview
Monte Carlo simulation tool to determine optimal early retirement age for Dutch residents.

## Dutch Retirement System Components

### Three Pillars of Dutch Retirement

#### Pillar 1: AOW (Algemene Ouderdomswet) - State Pension
- Flat-rate state pension from government
- Statutory retirement age: Moving toward 67 years and 3 months (2026+), will increase further
  - Age progression: 67 in 2024 → 67+3months by 2028, then linked to life expectancy
- Accrual: 2% per year of residence/work in Netherlands (between ages 15 and 67)
- Full AOW = 50 years of residence = 100% of full benefit
- Maximum annual benefit (2026): ~€15,000 (single) / ~€21,500 (partner) - indexes annually
- **Partner AOW Gap:** If partners have an age difference, the older partner gets their own AOW at the single/partner rate depending on household status. The younger partner receives nothing until their own AOW age.
  - **AOW-toeslag (partner supplement) was abolished** as of 1 April 2015 for households where the younger partner was born after 1 Jan 1950. Do not model a 50% top-up for the younger partner.
- **AOW claiming flexibility:** Unlike US Social Security, AOW has **no early claiming** option. You can only defer receipt; there is no standard actuarial uplift for deferral either. Calculator should reflect that AOW age is effectively fixed.
- No AOW premium once reaching AOW age → significantly lower tax rates

**AOW Calculator must account for:**
- User's birth year determines their AOW age
- Residence years between 15 and 67 = 2% per year
- Accrued AOW capital at retirement = years × annual benefit
- Partner age gap modeling

#### Pillar 2: Employer Pension (Pensioen)
- Built up through employer's pension fund (industry or company)
- Annual growth shown as "Factor A" on Uniform Pension Overview (UPO)
- Typical accrual: 1.75%-2.5% per year depending on fund
- Treated as defined benefit in projections
- **Indexation (Dekkingsgraad):** Pension funds only adjust for inflation if coverage ratio is sufficient. Calculator must model scenarios where pensions lag behind inflation.
- Factor A is deducted from jaarruimte calculation
- **Bedrag ineens (lump sum at retirement):** From 2025/2026 onward, retirees may take up to **10% of pillar 2 capital as a lump sum** at the pension start date. Critical as a bridge strategy for early retirees. Taxed as Box 1 income in the year received.

#### Pillar 3: Lijfrente (Private Pension)
- Voluntary, tax-advantaged retirement accounts (banks/insurers)
- Three massive tax advantages:
  1. **Contributions deductible**: Deducted from Box 1 gross income
  2. **Box 3 exempt**: Invisible to wealth tax while growing
  3. **Lower payout tax**: Taxed at post-retirement rates (~19% vs 49.5%)
- Must start drawing by end of 5th year after reaching AOW age (hard deadline)
- Types: lijfrenteverzekering, lijfrenterekening, koopsompolis

**Payout Options:**

| Option | Start Timing | Duration | Annual Limit |
|--------|--------------|----------|--------------|
| Tijdelijke Oudedagslijfrente | At or after AOW age | Min 5 years | €27,192 (2026 cap) |
| Levenslange Oudedagslijfrente | Any time | 20+ years (depends on AOW distance) | No limit |

**Payout Rules:**
- **Tijdelijke (Temporary)**: Start at AOW age, 5+ year duration, capped annual payout
  - If pot is large (e.g., €200k) and 5-year duration → €40k/yr > €27,192 limit
  - Calculator must force longer duration to meet legal threshold
- **Levenslange (Long-term)**: Start before AOW = duration of 20 + years_early
  - Example: retire at 63, AOW at 67 → min 24 years duration
  - No annual limit due to extended duration
- **Afkoop (Early cash-out)**: Heavily penalized (20% revisierente + full Box 1 tax)
  - Exception: pots under €5,513 (2026) can be cashed out penalty-free

**Death Benefits:**
- Bancaire Lijfrente (bank/investment): Remaining payouts go to heirs
- Verzekerde Lijfrente (insurance): Payouts stop at death (unless partner-survivor clause purchased)

### Tax Framework (2026 Rates)

#### Box 1: Income Tax (Work and Home)
Applies to: salary, pension payouts, lijfrente payouts

**Pre-AOW age (while working):**
| Bracket | Income Range | Tax Rate |
|---------|--------------|----------|
| 1 | Up to €38,883 | 35.75% |
| 2 | €38,883 - €78,426 | 37.56% |
| 3 | Above €78,426 | 49.50% |

**Post-AOW age (retired):**
- Tax rates in Brackets 1 & 2 drop to ~19%
- This is the core mechanism making lijfrente profitable

**Tax Credits (Heffingskortingen):**
Crucial for accurate net income calculations:
- *Algemene heffingskorting (General)*: Income-dependent, tapers to zero at higher incomes.
- *Arbeidskorting (Employment)*: Applies to working income only (not pension/lijfrente).
- *Ouderenkorting (Elderly)*: Applies post-AOW age, income-dependent.

**Zvw Contribution (Zorgverzekeringswet):**
- Income-dependent health insurance premium.
- In retirement: ~5.32% deducted directly from AOW, pension, and lijfrente payouts.

**Fiscaal Partnerschap (Fiscal Partnership):**
- Registered partners / married couples can freely allocate certain items between returns:
  - **Box 3 assets** — allocate to the partner with more unused exemption / lower effective rate.
  - **Hypotheekrenteaftrek & eigenwoningforfait** — allocate to the partner in the higher bracket (subject to the 37.48% cap).
  - Certain deductions (alimony, specific healthcare costs, gifts).
- Calculator should model **optimal allocation** each year, not a naive 50/50 split. This is one of the largest FIRE levers for Dutch couples.

**WW / ZW / WIA (Employment risk):**
- **WW (unemployment)**: Up to ~75% of last salary for 3 months, then 70%, max duration scales with work history (up to 24 months). Relevant for involuntary early exit modeling.
- **ZW (sick pay)**: Typically covered by employer for first 2 years at ≥70% of salary.
- **WIA/IVA (long-term disability)**: Kicks in after 2 years of illness. Affects income trajectory if modeled.

#### Box 2: Substantial Interest (Business Owners / DGA)
- Applies to dividends from a BV (>5% ownership).
- Relevant for entrepreneurs targeting FIRE via their holding company.
- Corporate tax (VPB) and Box 2 dividend tax considerations.

#### Box 3: Wealth Tax (Savings and Investments)
Applies to: savings, investments (excluding pension, lijfrente, home equity)

| Parameter | 2026 Rate | Future |
|-----------|-----------|--------|
| Exemption (Heffingsvrij vermogen) | €59,357 per person (€118,714 for partners) | Will increase |
| Tax Rate | 36% | Will increase |
| Fictitious Return - Cash/Savings | 1.28% | Variable |
| Fictitious Return - Investments | 6.00% | Variable |

Note: Transition to taxing **actual gains** planned for 2028 - significant change for investment-heavy portfolios

#### Box 3 Transition Risk
- Current system taxes fictitious returns (1.28% cash, 6% investments)
- 2028+: Tax actual returns (realized gains)
- Calculator should model both scenarios to show risk range
- Investment returns become fully visible to tax authority

#### Indexation of Tax Brackets
- All tax brackets, exemptions, and AOW franchises must be indexed annually to inflation to prevent severe bracket creep over 30-year simulations.

### Jaarruimte (Annual Margin) Formula
```
Jaarruimte = 0.30 × (Bruto Inkomen - AOW Franchise) - Factor A
```
- **Bruto Inkomen**: Gross annual income (capped at ~€137,000)
- **AOW Franchise**: ~€17,500 (portion assumed covered by state pension, indexes annually)
- **Factor A**: Pension built up via employer that year

**Reserveringsruimte (Reservation Margin):**
- Unused jaarruimte from past 10 years can be carried forward
- Can be used to make additional tax-free contributions

### House/Mortgage
- Eigen woning (owner-occupied): mortgage interest deductible (Box 1)
- **Hypotheekrenteaftrek (HRA) cap**: Deduction is capped at the **37.48% bracket rate (2026)**, not the top marginal rate. Model this explicitly for high-income users.
- **30-year deductibility limit**: Post-2001 mortgages only qualify for interest deduction for 30 years from origination. Track remaining deductible years.
- **Eigenwoningforfait**: Imputed income on the home's WOZ value (~0.35% of WOZ in 2026, tiered) is added to Box 1 income. Partially offsets interest deduction.
- **Aflossingseis**: Post-2013 mortgages must amortize (annuïtair/linear) within 30 years to qualify for HRA. Interest-only mortgages generally lose HRA.
- **Bijleenregeling**: Equity from a sold home reduces the deductible principal on a new mortgage. Relevant if the user plans to move during simulation.
- WOZ value for wealth tax (Box 3) — note that the primary residence itself sits in Box 1, not Box 3, but excess mortgage paydown moves wealth into Box 3.
- Excess mortgage can be used for retirement funding (extra aflossing)

## Project Structure

```
pensioencalc/
├── pyproject.toml          # uv package management (numpy, pandas, ruff, ty, pytest)
├── main.py                 # Entry point, CLI interface
├── monte_carlo.py          # Simulation engine
├── historical.py           # Historical returns data & firecalc-style simulation
├── models/
│   ├── person.py           # Person demographics, income, salary growth model
│   ├── household.py        # Household (partner, kids, fiscal partnership)
│   ├── aow.py              # AOW calculations & partner gap
│   ├── lijfrente.py        # Lijfrente products
│   ├── pensioen.py         # Occupational pension & indexation & bedrag ineens
│   ├── investments.py      # Investment portfolio (stocks + bonds, FX)
│   ├── house.py            # Mortgage, HRA cap, eigenwoningforfait, bijleenregeling
│   ├── taxes.py            # Dutch tax calculations, Zvw, heffingskortingen, partner allocation
│   ├── benefits.py         # Toeslagen (Zorgtoeslag, Huurtoeslag)
│   ├── estate.py           # Erfbelasting & schenkingsvrijstelling (optional)
│   └── healthcare.py       # Dutch healthcare costs, WLZ long-term care
├── scenarios/
│   ├── spending.py         # Spending models
│   └── early_retirement.py # Retirement scenarios
├── analysis/
│   ├── sensitivity.py      # Tornado / OAT / Sobol
│   └── metrics.py          # Success metrics, CVaR, SoRR attribution
├── tests/
    └── test_*.py
```

### FastAPI API / Dashboard (Future Phase)

The CLI is the v1. The architecture must support future exposure as a web API and dashboard without refactoring core logic.

**Design implications now:**
- All core computation lives in **pure, stateless functions / classes** in `models/`, `scenarios/`, and `monte_carlo.py`. No I/O, no global state, no CLI parsing.
- `MonteCarloSimulator` and tax calculators accept **dataclasses or Pydantic models** as input → easy to serialize/deserialize across API boundaries.
- Simulation results are returned as **plain dataclasses** (not printed, not written to stdout). The CLI wraps these; the API will wrap them identically.
- Configuration is already yaml-driven (`config.yaml`); a future endpoint can load and validate the same config.
- `historical.py` and `monte_carlo.py` are **CPU-bound and embarrassingly parallel** — add a `ProcessPoolExecutor` or `joblib` runner now so scaling to an API is just wrapping the call.
- Consider adding a `simulate_async` interface now (using `asyncio` + `concurrent.futures`) so HTTP endpoints can return immediately with a job ID and poll for results.

**Dashboard / API layers (future):**
```
pensioencalc/
├── api/                    # FastAPI routes, schemas, dependencies
│   ├── routes/
│   │   ├── simulation.py   # POST /simulate, GET /results/{job_id}
│   │   ├── scenario.py     # CRUD for named scenarios
│   │   └── config.py       # GET /config, PUT /config
│   └── schemas.py          # Pydantic request/response models
├── frontend/               # (future) React/Vue dashboard
│   └── ...
└── workers/               # (future) Background job processing
    └── ...
```

### Dependency Management (uv)
- Project uses `uv` for fast python package management.
- Runtime: `numpy`, `pandas`, `scipy` (for distributions & stats) for vectorized Monte Carlo over 10,000 iterations.
- Dev tooling pinned in `pyproject.toml`: `ruff` (lint + format), `ty` (Astral's type checker), `pytest` (+ `pytest-cov`), `hypothesis` (property-based tests for tax brackets).

### historical.py (FIRECalc-style)
- `Historical Returns`: Store actual historical annual returns (CSV data)
- `Meesman Returns`: MSCI World-based returns in EUR
- `run_historical_simulations()`: Test against every historical period
- `calculate_success_rate()`: % of periods where portfolio survived
- `percentile_results()`: Distribution of outcomes (10th, 50th, 90th percentile)
- **Approach**: For a 30-year retirement, run simulation against ALL 30-year windows (e.g., 1926-2024 gives ~70 overlapping 30-year periods)

### models/income.py
> Merged into `models/person.py` — keep salary growth model alongside demographics to avoid circular imports with tax/jaarruimte calculations.

- `SalaryGrowthModel`: Career progression modeling
- `get_salary_at_age()`: Salary based on age, experience curve
- `get_lijfrente_contribution_room()`: Calculate available lijfrente space based on income

## Core Modules

### monte_carlo.py
- `MonteCarloSimulator`: Main simulation class
- `run_simulations(n=10000)`: Run N simulations using vectorized operations (numpy)
- `calculate_retirement_probability()`: Probability of not outliving assets
- `find_optimal_retirement_age()`: Binary search for target probability

### models/person.py
- Age, birthdate
- Income (salary, bonuses)
- Current savings (bank, beleggingsrekening)
- Pension accrual rate
- Start date for simulations

### models/aow.py
- `AOWCalculator`
- Calculate accrued AOW based on residence years (2% per year, max 50 years)
- **AOW age lookup by birth year** (official SVB table, verify at build time):
  - Born ≤ 1 Oct 1956: 66y + 4m
  - Born 1957: 66y + 7m
  - Born 1958: 66y + 10m
  - Born 1959 (H1): 67y
  - Born 1959 (H2) – 1962: 67y (current statutory age)
  - Born 1963+: 67y + 3m (2028), then linked to life expectancy (`verhoging AOW-leeftijd`)
- **Partner Gap Logic**: Older partner receives their own AOW at reaching AOW age; younger partner receives **zero AOW income** until reaching their own AOW age. Do NOT model a partner-toeslag top-up (abolished 2015).
- **No early claim**; model deferral only if explicitly supported (no actuarial uplift under current law).
- Model AOW benefit indexing (inflation-adjusted annually, tied to minimum wage)

### models/lijfrente.py
- `LijfrenteProduct`: product type, balance, growth rate
- **Jaarruimte calculator**: `0.30 × (Bruto Inkomen - AOW Franchise) - Factor A`
- **Reserveringsruimte tracker**: Track carry-forward from past 10 years
- **Tax deduction benefit**: Calculate refund based on marginal tax rate
- **Payout phase modeling:**
  - Option A: Tijdelijke (5+ years, €27,192 annual cap in 2026)
  - Option B: Levenslange (20+ years duration, no annual limit)
  - Enforce legal duration based on start age vs AOW age
  - Calculate minimum duration if pot exceeds annual cap
- **Afkoop rules**: €5,513 threshold, 20% revisierente penalty
- **Death benefit handling**: Bancaire vs Verzekerde distinction

### models/pensioen.py
- Pillar 2 employer pension modeling.
- Support "Factor A" inputs.
- Calculate accumulated capital.
- **Indexation**: Apply probabilistic or configured indexation reduction if dekkingsgraad (coverage ratio) of the fund is low.

### models/investments.py
- `InvestmentPortfolio`: stocks/bonds allocation
- **Separate return series** for stocks and bonds (different mean, vol, and correlation). Do not model the portfolio as a single blended return.
  - Stocks (MSCI World EUR): ~7% nominal, ~4.5% real, ~15% vol
  - Bonds (EUR aggregate): ~2-3% nominal, ~0-1% real, ~5% vol
  - Stock/bond correlation: historically ~0, regime-dependent
- **Currency risk**: Document whether the benchmark fund (e.g., Meesman World) is EUR-hedged or unhedged. Unhedged introduces additional FX variance vs local-currency MSCI World. Default assumption: unhedged.
- **Rebalancing**: Annual rebalance to target allocation. Model **realized-gain tax** on rebalancing trades once the 2028 Box 3 regime takes effect.
- **Box 3 tax drag during accumulation**: Wealth tax on the fictitious return (~1.7%/yr on investments at 6% × 36% in 2026) must compound **annually during accumulation**, not be applied as a single endpoint deduction. This materially changes long-horizon outcomes.
- Volatility modeling (standard deviation) — lognormal by default, with optional fat-tailed (Student-t) mode

### models/taxes.py
- `DutchTaxCalculator`
- **Tax Brackets Indexation**: Ensure brackets grow with inflation over simulation timeframe.
- **Box 1 progressive rates (2026, pre-AOW age):**
  - Up to €38,883: 35.75%
  - €38,883-€78,426: 37.56%
  - Above €78,426: 49.50%
- **Box 1 post-AOW age:**
  - First two brackets drop to ~19%
- **Tax Credits (Heffingskortingen)**: Implement Algemene heffingskorting, Arbeidskorting, and Ouderenkorting.
- **Zvw Contribution**: Calculate ~5.32% deduction from retirement income streams.
- **Box 2 (DGA)**: Dividend taxes and corporate tax integration for business owners.
- **Box 3 wealth tax (2026):**
  - Exemption: €59,357 (€118,714 for partners)
  - Rate: 36%
  - Fictitious returns: 1.28% cash, 6.00% investments
- Lijfrente taxation at redemption (at post-retirement rates)
- Handle AOW premium cessation at AOW age

### models/benefits.py
- Determine eligibility for **Zorgtoeslag** (Healthcare allowance) and **Huurtoeslag** (Rent allowance) based on simulated Box 1 income and Box 3 wealth. This is especially crucial for FIRE scenarios with low taxable income.

### scenarios/spending.py
- `SpendingModel`: base class
- `FixedSpending`: constant real spending
- `VariableSpending`: health/nursing care adjustments
- `GeometricSpending`: rising with inflation
- `GuardrailsSpending`: dynamic adjustment based on portfolio value
  - Floor/ceiling on annual spending changes (e.g., ±10%)
  - Increase if portfolio >20% above target
  - Decrease if portfolio <20% below target
  - More realistic than rigid withdrawal rates

### scenarios/early_retirement.py
- `RetirementScenario`: age, contributions until then
- `CoastFI`: age when investments can grow to target
- `SafeWithdrawalRate`: determine sustainable spending

## Monte Carlo Simulation Logic

### Hybrid Approach (FIRECalc + Stochastic)

**1. Historical Simulation (FIRECalc-style)**
```
For each starting year in historical data:
    1. Apply actual returns for that 30-year window
    2. Model inflation from historical CPI data
    3. Calculate year-by-year (same as below)
    4. Track portfolio value
    5. Record success/failure for that period
```
- Success rate = % of historical periods where portfolio survived

**2. Stochastic Monte Carlo**
```
For each simulation (n iterations, e.g., 10000):
    1. Generate correlated random paths:
       - Stock returns (lognormal or Student-t)
       - Bond returns (lognormal)
       - Inflation path (random around 2%)
       - Draw jointly from historical covariance matrix (stocks/bonds/inflation)
         to preserve the negative stock-inflation and stock-bond correlations.
    2. Optional: bootstrap blocks of consecutive years from historical data
       instead of i.i.d. draws (preserves autocorrelation and regime effects).
    3. Calculate year-by-year:
        - Investment growth (stocks, bonds separately, then rebalance)
        - Contributions (salary, pension, lijfrente)
        - Withdrawals (spending model)
        - Tax impacts (Box 1, 2, 3, Zvw, Credits, eigenwoningforfait, HRA)
        - Fiscal-partner optimal allocation (Box 3, HRA)
        - Toeslagen (Zorgtoeslag, Huurtoeslag)
        - AOW receipt (at statutory age, accounting for partner gaps)
        - Mortgage amortization, HRA phase-out at 30-year limit
        - Rebalancing tax (post-2028 Box 3 regime)
    4. Track portfolio value until death or age 100
    5. Record: success/failure, final age, total spending, shortfall magnitude
```

### Sequence-of-Returns Risk (SoRR)
- Bad returns in the **first ~10 years** of retirement disproportionately drive failure in long horizons.
- Report SoRR explicitly: correlation between success and early-period realized returns.
- Guardrails spending model partially mitigates SoRR and should be compared head-to-head with fixed withdrawal.

### Income Growth (Age/Experience Curve)
- Model career progression with diminishing returns
- Formula: `salary(age) = salary_entry * (1 + early_career_growth)^early_years * (1 + late_career_growth)^late_years`
- Dutch context: CAO agreements often specify scale increments
- Affects: tax bracket progression, jaarruimte calculation, savings capacity

## Key Assumptions & Parameters (Configurable)

| Parameter | Default | Range |
|-----------|---------|-------|
| Current age | 30 | 20-60 |
| Target retirement age | 65 | 50-75 |
| Life expectancy | 90 | 80-100 |
| Stock allocation | 70% | 0-100% |
| Expected real return | 4.5% | 2-7% |
| Real return volatility | 15% | 5-20% |
| Inflation | 2% | 1-4% |
| Safe withdrawal rate | 4% | 3-5% |

### Data Sources

### CBS (Centraal Bureau voor de Statistiek)
Primary source for Dutch-specific demographic and economic data:
- **Life expectancy / mortality tables**: CBS Dutch life tables (Sterftetafels) for stochastic mortality modeling
- **Household wealth statistics**: Box 3 holdings, mortgage debt, owner-occupied housing data
- **Income and labour participation**: Labour force data for salary growth calibration
- **Healthcare costs**: WLZ eigen bijdrage distributions, Zorgtoeslag eligibility thresholds
- **AOW accrual and demographics**: Residence years distribution, partner age gap statistics
- CBS Open Data API (CBS Open Data) and StatLine DB provide programmatic access to all datasets
- Integrate via `cbsodpy` library or direct CSV/parquet downloads refreshed annually

### Stock / Financial Market Data
- **Historical returns**: Meesman World Index (MSCI World EUR unhedged), or similar low-cost index funds
- **Real-time / fresh data**: Yahoo Finance (`yfinance` Python library), or commercial alternatives (Bloomberg, Refinitiv)
- **Pension fund coverage ratios (dekkingsgraad)**: DNB (De Nederlandsche Bank) publishes real-time coverage data per fund
- **FX data**: ECB exchange rates API for currency-hedged vs unhedged return adjustments
- **Bond yields**: DGS/Eurostat for EUR aggregate bond returns
- **Inflation (CPI)**: CBS statline for Dutch CPI, Eurostat for harmonized indices

### Data Storage
```
pensioencalc/
├── data/
│   ├── returns.csv           # Historical stock/bond/inflation returns (year, stock, bond, cpi)
│   ├── cbs/                  # CBS statline downloads (parquet or CSV)
│   │   ├── mortality_cbs.csv
│   │   ├── wealth_distribution.csv
│   │   └── healthcare_costs.csv
│   └── market/               # Market data snapshots
└── ...
```
pensioencalc/
├── data/
│   ├── returns.csv           # Historical stock/bond/inflation returns (year, stock, bond, cpi)
│   ├── cbs/                  # CBS statline downloads (parquet or CSV)
│   │   ├── mortality_cbs.csv
│   │   ├── wealth_distribution.csv
│   │   └── healthcare_costs.csv
│   └── market/               # Market data snapshots
└── ...
```

### Lifecycle / Glide-Path Modeling
Many Dutch pension funds automatically de-risk contributions as participants approach retirement:
- **Career phase (age 20-50)**: High equity allocation (e.g., 80-100% MSCI World)
- **Pre-retirement phase (age 50-60)**: Gradual shift to balanced (e.g., 60/40)
- **Near-retirement (age 60-67)**: Capital preservation (e.g., 40/60 or matching hedge)
- **Retirement phase (post-AOW)**: Drawdown-focused allocation (e.g., 30/70)
- Calculator should model a configurable glide-path, or use the pension fund's built-in lifecycle if the user provides their fund's details
- Some funds use "duration matching" for their bond portfolio near retirement — model this explicitly

## Missing Components (to add)

#### Historical Returns Model (FIRECalc-style)
- **FIRECalc approach**: Test plan against every historical period of equal length
- Instead of random normal distribution, use actual historical annual returns
- For a 30-year retirement: test against ALL 30-year windows in history
- Meesman world index follows MSCI World Index (~7.5% nominal, ~4.5% real historically)

#### Additional Dutch-Specific Considerations
1. **Healthcare costs**: Eigen risico (€400+/year), monthly premiums (~€150/month)
2. **WIA/IVA**: Disability insurance, affects income if unable to work
3. **WLZ (Wet Langdurige Zorg)**: Potential long-term care costs at older ages; income-dependent eigen bijdrage can be substantial in nursing-home scenarios.
4. **Kinderbijslag**: Child benefit if children (€250-300/quarter per child)
5. **Mortgage amortization schedule**: Principal paydown over time
6. **Home equity in retirement**: Sell house, rent, or release equity (opreken/verzilverlening)
7. **Inkomenstoeslag**: Supplementary income support for low-income retirees
8. **Oudedagsreserve (FOR)**: Self-employed-specific retirement reserve. Note: **new FOR additions were abolished as of 1 Jan 2023**; existing balances can still be unwound. Model legacy balances only.
9. **Erfbelasting (inheritance tax)**: Relevant if bequest is a goal. Rates and exemptions vary by relationship (partner, children, other). Calculator should optionally project estate tax on terminal portfolio.
10. **Schenkingsvrijstelling (gift tax exemptions)**: Annual tax-free gifts to children (~€6,700/yr in 2026) can be part of a drawdown/estate strategy. Optional modeling.

## Success Metrics & Reporting

### Success Definition (configurable)
Report multiple metrics side-by-side — a single "success rate" number is misleading:

| Metric | Definition |
|--------|------------|
| **Strict success** | Portfolio > €0 at end of life expectancy |
| **Bequest success** | Portfolio ≥ target bequest (e.g., €100k) at death |
| **95% CVaR shortfall** | Average shortfall in the worst 5% of runs (euros below zero or below bequest target) |
| **Time-to-ruin distribution** | Percentile ages at which portfolio first hits zero |
| **Spending-adjusted success** | % of runs where guardrails spending stayed above a user-defined floor |
| **Median terminal wealth** | 50th-percentile end-of-life portfolio (real euros) |

### Sensitivity Analysis
- **Tornado chart**: rank input parameters by impact on success probability.
- Default parameters to vary: real return, inflation, stock/bond allocation, retirement age, target spending, AOW age, Box 3 regime, pension indexation factor.
- **One-at-a-time (OAT)** sweep over ±1σ ranges per parameter.
- Optional: Sobol indices for global sensitivity if compute allows.

### Scenario Comparison
- Compare retirement ages side-by-side (e.g., 55 vs 58 vs 62 vs 67).
- Compare lijfrente payout strategies (tijdelijk vs levenslang vs bedrag-ineens bridge).
- Compare fiscal-partner allocation strategies (naive 50/50 vs optimized).

## User Interface

### CLI (main.py)
- Input current age, income, savings
- Input partner details (optional)
- Input mortgage details (optional)
- Select spending model
- Select retirement scenarios to compare
- Output: probability distributions, charts

### Data Export
- Allow exporting raw simulation data to CSV or JSON formats for further custom analysis in tools like Excel, PowerBI, or custom scripts.

### Configuration File (config.yaml)
```yaml
person:
  age: 35
  salary: 75000
  savings: 50000
  career_stage: mid_career
  residence_years: 30

household:
  partner_age: 34
  combined_income: true
  fiscal_partner: true
  partner_allocation_strategy: optimal   # optimal | even | primary

income_growth:
  early_career_years: 10
  early_career_growth: 0.06
  mid_career_growth: 0.04
  late_career_growth: 0.02

pension:
  accrual_rate: 0.025
  current_pension: 100000
  factor_a_per_year: 5000
  aow_franchise: 17500
  expected_indexation: 0.8  # e.g., indexation only covers 80% of inflation

lijfrente:
  current_balance: 25000
  contribution_per_year: 5000
  reserveringsruimte: 50000
  payout_option: tijdelijk
  payout_start_age: 67
  payout_duration: 10

aow:
  birth_year: 1990
  residence_years: 30
  early_claim_age: 65
  late_claim_age: 70

house:
  mortgage: 250000
  woz: 350000
  origination_year: 2015        # for HRA 30-year limit tracking
  interest_rate: 0.035
  remaining_term: 30
  amortization: annuitair       # annuitair | lineair | aflossingsvrij
  eigenwoningforfait_rate: 0.0035
  hra_max_deduction_rate: 0.3748

investments:
  current_balance: 100000
  stock_allocation: 0.7
  fund: meesman_world
  hedged: false
  stock_return_mean: 0.045       # real
  stock_return_vol: 0.15
  bond_return_mean: 0.005        # real
  bond_return_vol: 0.05
  stock_bond_correlation: 0.0
  stock_inflation_correlation: -0.2
  rebalance_frequency: annual
  return_distribution: lognormal  # lognormal | student_t | bootstrap

tax:
  box3_exemption: 59357
  box3_rate: 0.36
  fictitious_return:
    cash: 0.0128
    investments: 0.06
  box3_future:
    enabled: true
    expected_return: 0.07
  tijdelijke_cap: 27192
  kleine_lijfrente_afkoop: 5513
  revisierente: 0.20

simulation:
  mode: both
  n_iterations: 10000
  historical_start_year: 1970
  aow_age: 67

retirement:
  target_spending: 40000
  spending_model: guardrails
  guardrails:
    floor: 0.8
    ceiling: 1.2
    max_change: 0.1

success_metric:
  primary: strict            # strict | bequest | cvar
  bequest_target: 0
  cvar_level: 0.05

sensitivity:
  enabled: true
  method: tornado            # tornado | oat | sobol
  parameters:
    - stock_return_mean
    - inflation
    - stock_allocation
    - target_spending
    - retirement_age
```

## Implementation Phases

1. **Phase 1 - Project Setup & Core Models**: `uv` init (with `ruff`/`ty`/`pytest`), Person+income, Household+fiscal partnership, AOW (with partner gaps, no early claim), Tax calculations (credits, Zvw, brackets indexation, partner allocation).
2. **Phase 2 - Financial Products**: Investments (stocks+bonds, correlations, FX), lijfrente, pensioen (with indexation, bedrag ineens), House (HRA cap, eigenwoningforfait, bijleenregeling, 30-yr limit).
3. **Phase 3 - Monte Carlo Engine**: Numpy/Pandas vectorized simulation engine with correlated draws, bootstrap option, Box 3 tax drag compounding, rebalancing tax.
4. **Phase 4 - Scenarios & Benefits**: Toeslagen, Spending models (incl. guardrails), retirement scenarios, optional estate/gift modeling.
5. **Phase 5 - Analysis & Reporting**: Success metrics (strict/bequest/CVaR), SoRR attribution, sensitivity (tornado/OAT/Sobol), scenario comparison.
6. **Phase 6 - CLI & Output**: User interface, charting, CSV/JSON data export.
7. **Phase 7 - API & Dashboard** (future): FastAPI endpoints wrapping the same core simulation engine, async job processing, Pydantic schemas, future React/Vue dashboard.
