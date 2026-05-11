Usage
=====

Basic Usage
-----------

Run the simulation with the default ``config.yaml`` in the current directory::

    python -m main

Custom Configuration
--------------------

Specify a custom config file path::

    python -m main /path/to/custom_config.yaml

CLI Output
----------

After running a simulation, the CLI displays:

* **Success Rate (strict)**: Percentage of simulations where portfolio remained > €0 at end of life expectancy
* **Success Rate (bequest)**: Percentage where terminal wealth met the bequest target
* **Terminal Wealth (p10/p50/p90)**: Final portfolio value distribution at end of retirement
* **CVaR (5% and 10%)**: Average shortfall in the worst 5%/10% of scenarios that failed
* **Median Ruin Age**: Age at which portfolio depletes in the median failure scenario
* **SoRR Correlation**: Sequence-of-Returns Risk — correlation between early returns and terminal outcome

Example output::

    Stochastic Simulation (10000 iterations):
      Success rate (strict):   87.3%
      Success rate (bequest):   72.1%
      Median terminal wealth:  €  150,432
      Terminal wealth — p10:   €   12,847
      Terminal wealth — p90:   €  823,105
      CVaR (5% shortfall):     €   45,230
      CVaR (10% shortfall):    €   32,100
      Median ruin age:         88
      SoRR correlation:           0.342

Understanding the Metrics
-------------------------

Success Rate
^^^^^^^^^^^

The success rate indicates the percentage of Monte Carlo simulations where the
retiree did not run out of money during retirement. A target success rate is
typically 90-95%. PensioenCalc reports two variants:

- **Strict success**: Portfolio > €0 at end of life expectancy
- **Bequest success**: Portfolio ≥ bequest target (configured via ``success_metric.bequest_target``)

Terminal Wealth
^^^^^^^^^^^^^^^

The final portfolio value distribution at end of retirement:

- **p10 (10th percentile)**: Poor outcomes — 10% of runs ended with this amount or less
- **p50 (median)**: Expected outcome — half of runs ended above this
- **p90 (90th percentile)**: Favorable outcomes — only 10% of runs exceeded this

CVaR (Conditional Value at Risk)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

CVaR measures the average shortfall in the worst N% of scenarios that failed.
For example, CVaR (5%) = €45,000 means the average deficit in the worst 5%
of failures is €45,000. This is more informative than just the success rate,
as it captures *how badly* failures occur.

SoRR (Sequence-of-Returns Risk)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

SoRR correlation measures how much early retirement returns drive overall outcomes.
A positive correlation (e.g., 0.34) means bad returns in the first few years
disproportionately drive failures — the key risk for long retirements.

Median Ruin Age
^^^^^^^^^^^^^^^

The median age at which the portfolio depletes in failure scenarios. Combined
with life expectancy, this tells you how much buffer exists before collapse.

Scenario Comparison
-------------------

When ``scenarios.compare`` is configured in ``config.yaml``, the CLI also
displays a table comparing multiple retirement scenarios side-by-side::

    === Scenario Comparison ===
    Scenario              Ret.Age   Spending    Success   Median TW
    --------------------------------------------------------------
    retire_62              62   € 25,000    73.2%   €  98,432
    retire_65              65   € 25,000    85.1%   € 156,780
    retire_67              67   € 25,000    91.4%   € 212,340

Data Export
-----------

When ``scenarios.results_dir`` is configured, PensioenCalc exports:

- ``summary.csv`` — Key metrics per row
- ``portfolio_paths.csv`` — All simulation paths (can be large)
- ``scenarios.csv`` — Scenario comparison results
- ``simulation_results.json`` — Full results for programmatic use

Building the Docs
-----------------

To build this documentation::

    uv run sphinx-build -b html docs/ docs/_build/html

Then open ``docs/_build/html/index.html`` in a browser.