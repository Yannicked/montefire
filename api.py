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
            <h3>Configuration (JSON)</h3>
            <textarea id="configInput"></textarea>
            <br><br>
            <button onclick="runSim()">Calculate</button>
        </div>
        <div class="right">
            <h3>Results</h3>
            <pre id="resultsOutput">Run a calculation to see results...</pre>
        </div>
    </div>
    <script>
        // Load default config
        fetch('/api/default_config')
            .then(res => res.json())
            .then(data => {
                document.getElementById('configInput').value = JSON.stringify(data, null, 2);
            });

        function runSim() {
            const btn = document.querySelector('button');
            btn.disabled = true;
            btn.innerText = 'Calculating...';
            const configStr = document.getElementById('configInput').value;
            let configObj;
            try {
                configObj = JSON.parse(configStr);
            } catch (e) {
                alert("Invalid JSON configuration");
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
