"""CLI entry point for the Smart Agriculture Decision-Making Agent."""

import argparse
import json
from typing import Dict

from smart_agri_agent.agent import DecisionReport, SmartAgriAgent
from smart_agri_agent.crops import CROPS, GROWTH_STAGES
from smart_agri_agent.dashboard import start_dashboard
from smart_agri_agent.sensors import EnvironmentSimulator, FieldState

PRESET_SCENARIOS: Dict[str, FieldState] = {
    "default": FieldState(
        crop="wheat",
        growth_stage="vegetative",
        soil_moisture=36.0,
        soil_ph=6.4,
        nitrogen=85.0,
        phosphorus=42.0,
        potassium=38.0,
        temperature_c=26.0,
        humidity_pct=58.0,
        rain_forecast_mm=0.0,
        pest_index=0.25,
    ),
    "drought": FieldState(
        crop="maize",
        growth_stage="flowering",
        soil_moisture=22.0,
        soil_ph=6.5,
        nitrogen=100.0,
        phosphorus=50.0,
        potassium=60.0,
        temperature_c=35.0,
        humidity_pct=30.0,
        rain_forecast_mm=0.0,
        pest_index=0.35,
    ),
    "rain_smart": FieldState(
        crop="tomato",
        growth_stage="vegetative",
        soil_moisture=44.0,
        soil_ph=6.3,
        nitrogen=110.0,
        phosphorus=60.0,
        potassium=100.0,
        temperature_c=23.0,
        humidity_pct=70.0,
        rain_forecast_mm=15.0,
        pest_index=0.20,
    ),
    "pest_outbreak": FieldState(
        crop="rice",
        growth_stage="flowering",
        soil_moisture=72.0,
        soil_ph=6.1,
        nitrogen=125.0,
        phosphorus=48.0,
        potassium=55.0,
        temperature_c=29.0,
        humidity_pct=84.0,
        rain_forecast_mm=2.0,
        pest_index=0.60,
    ),
}


def print_report(state: FieldState, report: DecisionReport) -> None:
    """Print a formatted decision report to stdout."""
    print("=" * 68)
    print(
        f"DAY {report.day} | Crop: {report.crop} ({report.growth_stage}) | "
        f"Health Score: {report.health_score}/100"
    )
    print(
        f"Sensors: Moisture={state.soil_moisture}% | pH={state.soil_ph} | "
        f"NPK=({state.nitrogen}, {state.phosphorus}, {state.potassium}) mg/kg"
    )
    print(
        f"Weather: Temp={state.temperature_c}C | Humidity={state.humidity_pct}% | "
        f"RainForecast={state.rain_forecast_mm}mm | PestIndex={state.pest_index}"
    )
    print("-" * 68)
    for rec in report.actions:
        amt = f" [{rec.amount}]" if rec.amount else ""
        print(f"  [{rec.priority:<8}] {rec.category}: {rec.action}{amt}")
        print(f"             Reason: {rec.reason}")
    if report.water_saved_mm > 0:
        print(f"  * Rain-aware optimization saved {report.water_saved_mm} mm of water.")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Smart Agriculture Decision-Making Agent CLI"
    )
    parser.add_argument(
        "--scenario",
        choices=sorted(PRESET_SCENARIOS.keys()),
        default="default",
        help="Preset field scenario to load",
    )
    parser.add_argument("--crop", choices=sorted(CROPS.keys()), help="Override crop type")
    parser.add_argument("--stage", choices=GROWTH_STAGES, help="Override growth stage")
    parser.add_argument("--moisture", type=float, help="Override soil moisture (%)")
    parser.add_argument("--rain", type=float, help="Override 24h rain forecast (mm)")
    parser.add_argument("--days", type=int, default=1, help="Number of days to simulate")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of text")
    parser.add_argument("--web", action="store_true", help="Launch interactive web dashboard")
    parser.add_argument("--port", type=int, default=8080, help="Port for web dashboard")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if args.web:
        start_dashboard(port=args.port)
        return

    state = PRESET_SCENARIOS[args.scenario]
    if args.crop:
        state.crop = args.crop
    if args.stage:
        state.growth_stage = args.stage
    if args.moisture is not None:
        state.soil_moisture = args.moisture
    if args.rain is not None:
        state.rain_forecast_mm = args.rain

    agent = SmartAgriAgent()
    sim = EnvironmentSimulator(seed=42)
    reports = []

    for _ in range(max(1, args.days)):
        report = agent.decide(state)
        if args.json:
            reports.append(report.to_dict())
        else:
            print_report(state, report)

        state = sim.step(
            state,
            irrigation_mm=report.irrigation_mm,
            fertilizer_npk=report.fertilizer_npk,
            pesticide_applied=report.pesticide_applied,
        )

    if args.json:
        print(json.dumps(reports, indent=2))


if __name__ == "__main__":
    main()
