from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from main import (
    Config,
    build_person,
    build_aow,
    build_pensioen,
    build_lijfrente_tracker,
    SimulationParams,
    MonteCarloSimulator,
    build_accumulation_params,
    build_retirement_income_streams,
)
from analysis.metrics import aggregate_simulation_result
from scenarios.early_retirement import CoastFICalculator

app = FastAPI()

html_content = """
<!DOCTYPE html>
<html>
<head>
    <title>Pension Calculator</title>
    <style>
        body { font-family: Arial, sans-serif; margin: 40px; }

        .config-form { display: flex; flex-direction: column; gap: 15px; }
        .section { background: #fff; padding: 15px; border-radius: 5px; border: 1px solid #ddd; }
        .section h4 { margin-top: 0; border-bottom: 1px solid #eee; padding-bottom: 5px; }
        .field { margin-bottom: 10px; }
        .field label { display: block; font-weight: bold; font-size: 0.9em; color: #333; }
        .field input { display: block; width: 100%; padding: 8px; margin-top: 4px; box-sizing: border-box; border: 1px solid #ccc; border-radius: 4px; }
        .field label[title]:hover::after { content: attr(title); display: block; font-size: 0.8em; color: #666; font-weight: normal; margin-top: 2px; }

        .container { display: flex; gap: 20px; }
        .left { flex: 1; }
        .right { flex: 1; padding: 20px; background: #f9f9f9; border-radius: 8px; }
        textarea { width: 100%; height: 500px; font-family: monospace; }
        button { padding: 10px 20px; font-size: 16px; cursor: pointer; }
        pre { white-space: pre-wrap; }
    </style>
</head>
<body>
    <h1>Pension Calculator</h1>
    <div class="container">
        <div class="left">
    <h3>Configuration</h3>
    <form id="configForm" class="config-form">
        <div class="section">
            <h4>Person Details</h4>
            <div class="field">
                <label title="Current age in years">Age: <input type="number" id="person_age" required></label>
            </div>
            <div class="field">
                <label title="Current gross annual salary">Salary (€): <input type="number" id="person_salary" step="1000" required></label>
            </div>
            <div class="field">
                <label title="Current savings balance">Savings (€): <input type="number" id="person_savings" step="1000" required></label>
            </div>
        </div>

        <div class="section">
            <h4>Pension Settings</h4>
            <div class="field">
                <label title="Annual accrual rate for employer pension">Pension Accrual Rate: <input type="number" id="pension_accrual_rate" step="0.001" required></label>
            </div>
            <div class="field">
                <label title="Current value of employer pension">Current Pension (€): <input type="number" id="person_current_pension" step="1000" required></label>
            </div>
        </div>

        <div class="section">
            <h4>Investments</h4>
            <div class="field">
                <label title="Current balance of personal investments">Current Investments (€): <input type="number" id="investments_current_balance" step="1000" required></label>
            </div>
            <div class="field">
                <label title="Percentage of portfolio in stocks (0.0 to 1.0)">Stock Allocation: <input type="number" id="investments_stock_allocation" step="0.05" required></label>
            </div>
        </div>

        <div class="section">
            <h4>Retirement Goals</h4>
            <div class="field">
                <label title="Target age to stop working">Target Retirement Age: <input type="number" id="retirement_age" required></label>
            </div>
            <div class="field">
                <label title="Desired annual spending in retirement">Target Spending (€): <input type="number" id="retirement_target_spending" step="1000" required></label>
            </div>
        </div>

        <button type="button" onclick="runSim()">Calculate</button>
    </form>
    <div style="margin-top:20px; font-size:0.9em; color:#666;">
        <details>
            <summary>Advanced Configuration (Raw JSON)</summary>
            <textarea id="configInput" style="width:100%; height:300px; margin-top:10px;"></textarea>
            <button type="button" onclick="updateFormFromJson()">Sync to Form</button>
        </details>
    </div>
    </div>
        <div class="right">
            <h3>Results</h3>
            <pre id="resultsOutput">Run a calculation to see results...</pre>
        </div>
    </div>
    <script>

        // Load default config
        let defaultConfig = {};

        fetch('/api/default_config')
            .then(res => res.json())
            .then(data => {
                defaultConfig = data;
                document.getElementById('configInput').value = JSON.stringify(data, null, 2);
                updateFormFromJson();
            });

        function updateFormFromJson() {
            try {
                const config = JSON.parse(document.getElementById('configInput').value);

                // Person
                document.getElementById('person_age').value = config.person.age;
                document.getElementById('person_salary').value = config.person.salary;
                document.getElementById('person_savings').value = config.person.savings;
                document.getElementById('person_current_pension').value = config.person.current_pension;
                document.getElementById('pension_accrual_rate').value = config.person.pension_accrual_rate;

                // Investments
                document.getElementById('investments_current_balance').value = config.investments.current_balance;
                document.getElementById('investments_stock_allocation').value = config.investments.stock_allocation;

                // Retirement
                document.getElementById('retirement_age').value = config.retirement.retirement_age;
                document.getElementById('retirement_target_spending').value = config.retirement.target_spending;
            } catch (e) {
                console.error("Failed to parse JSON", e);
            }
        }

        function updateJsonFromForm() {
            try {
                const config = JSON.parse(document.getElementById('configInput').value);

                // Person
                config.person.age = parseInt(document.getElementById('person_age').value) || config.person.age;
                config.person.salary = parseFloat(document.getElementById('person_salary').value) || config.person.salary;
                config.person.savings = parseFloat(document.getElementById('person_savings').value) || config.person.savings;
                config.person.current_pension = parseFloat(document.getElementById('person_current_pension').value) || config.person.current_pension;
                config.person.pension_accrual_rate = parseFloat(document.getElementById('pension_accrual_rate').value) || config.person.pension_accrual_rate;

                // Investments
                config.investments.current_balance = parseFloat(document.getElementById('investments_current_balance').value) || config.investments.current_balance;
                config.investments.stock_allocation = parseFloat(document.getElementById('investments_stock_allocation').value) || config.investments.stock_allocation;

                // Retirement
                config.retirement.retirement_age = parseInt(document.getElementById('retirement_age').value) || config.retirement.retirement_age;
                config.retirement.target_spending = parseFloat(document.getElementById('retirement_target_spending').value) || config.retirement.target_spending;

                document.getElementById('configInput').value = JSON.stringify(config, null, 2);
                return config;
            } catch(e) {
                console.error("Error updating JSON from form", e);
                return null;
            }
        }

        function runSim() {
            const btn = document.querySelector('button');
            btn.disabled = true;
            btn.innerText = 'Calculating...';

            const configObj = updateJsonFromForm();
            if (!configObj) {
                alert("Invalid configuration parameters");
                btn.disabled = false;
                btn.innerText = 'Calculate';
                return;
            }

            fetch('/api/simulate', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(configObj)
            })

            .then(res => res.json())
            .then(data => {
                if (data.error) {
                    document.getElementById('resultsOutput').innerText = "Error: " + data.error;
                } else {
                    document.getElementById('resultsOutput').innerText = JSON.stringify(data, null, 2);
                }
            })
            .catch(err => {
                document.getElementById('resultsOutput').innerText = "Error: " + err;
            })
            .finally(() => {
                btn.disabled = false;
                btn.innerText = 'Calculate';
            });
        }
    </script>
</body>
</html>
"""


@app.get("/", response_class=HTMLResponse)
async def get_index():
    return html_content


@app.get("/api/default_config")
async def get_default_config():
    cfg = Config.from_yaml("config.yaml")
    return cfg.model_dump()


@app.post("/api/simulate")
async def simulate(cfg: Config):
    try:
        person = build_person(cfg)
        aow = build_aow(cfg)
        pensioen = build_pensioen(cfg, person)
        lijfrente = build_lijfrente_tracker(cfg)

        n_iter = cfg.simulation.n_iterations
        retirement_age = cfg.retirement.retirement_age
        life_expectancy = cfg.retirement.life_expectancy
        aow_age_tuple = aow.aow_age
        aow_age = aow_age_tuple[0]

        params = SimulationParams(
            n_iterations=n_iter,
            stock_allocation=cfg.investments.stock_allocation,
            stock_mean=cfg.investments.stock_return_mean,
            stock_vol=cfg.investments.stock_return_vol,
            bond_mean=cfg.investments.bond_return_mean,
            bond_vol=cfg.investments.bond_return_vol,
            stock_bond_correlation=cfg.simulation.stock_bond_correlation,
            stock_inflation_correlation=cfg.simulation.stock_inflation_correlation,
            return_distribution=cfg.simulation.return_distribution,
            box3_exemption=cfg.simulation.box3_exemption,
            box3_rate=cfg.simulation.box3_rate,
        )

        sim = MonteCarloSimulator(params)
        accumulation = build_accumulation_params(cfg, person, retirement_age)

        income_streams = build_retirement_income_streams(
            aow,
            pensioen,
            lijfrente,
            n_iter,
            retirement_age,
            life_expectancy,
            aow_age,
            accumulation=accumulation,
        )

        total_portfolio = (
            cfg.investments.current_balance + cfg.lijfrente.current_balance
        )
        if pensioen.products:
            total_portfolio += pensioen.products[0].current_balance

        result = sim.run_with_accumulation(
            retirement_age=retirement_age,
            life_expectancy=life_expectancy,
            annual_spending=cfg.retirement.target_spending,
            initial_portfolio=total_portfolio,
            income_streams=income_streams,
            accumulation=accumulation,
        )

        bequest_target = float(cfg.success_metric.bequest_target)
        metrics = aggregate_simulation_result(result, bequest_target=bequest_target)

        fire_target = cfg.retirement.target_spending / cfg.investments.stock_return_mean
        calc = CoastFICalculator(
            target_fire_number=fire_target,
            target_spending=cfg.retirement.target_spending,
        )
        monthly_contrib = cfg.investments.contribution_per_year / 12
        coast_result = calc.find_coast_fi_age(
            current_age=person.age,
            current_portfolio=total_portfolio,
            monthly_contribution=monthly_contrib,
            life_expectancy=life_expectancy,
        )

        metrics_dict = {
            "success_rate_strict": metrics.strict_success_rate,
            "success_rate_bequest": metrics.bequest_success_rate,
            "median_terminal_wealth": metrics.median_terminal,
            "p10_terminal_wealth": metrics.p10_terminal,
            "p90_terminal_wealth": metrics.p90_terminal,
            "cvar_5pct": metrics.cvar_5pct,
            "cvar_10pct": metrics.cvar_10pct,
            "median_ruin_age": metrics.median_ruin_age,
            "sorr_correlation": metrics.sorr_correlation,
        }

        response = {
            "metrics": metrics_dict,
        }

        if coast_result:
            response["coast_fi"] = {
                "coast_age": coast_result.coast_age,
                "required_portfolio": coast_result.required_portfolio_at_coast,
                "monthly_contribution": coast_result.monthly_contribution_needed,
            }

        return response
    except Exception as e:
        return {"error": str(e)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="127.0.0.1", port=8000)
