# Smart Agriculture Decision-Making Agent

A zero-dependency Python mini-project implementing an autonomous, explainable **Smart Agriculture Decision-Making Agent** for precision farming.

## Architecture

The agent follows a closed-loop **Sense -> Analyze -> Decide -> Act** cycle:

1. **Perception (`smart_agri_agent/sensors.py`)**: Captures soil moisture, pH, N-P-K levels, ambient temperature, humidity, 24h rain forecast, and pest pressure (`FieldState`), plus an `EnvironmentSimulator` for multi-day closed-loop runs.
2. **Crop Knowledge Base (`smart_agri_agent/crops.py`)**: Stores agronomic thresholds (wilting point, optimal moisture, pH, temperature, target NPK) for **Wheat**, **Rice**, **Tomato**, and **Maize**.
3. **Decision Engine (`smart_agri_agent/agent.py`)**:
   - **Rain-Aware Irrigation**: Schedules exact irrigation volumes (`mm` / `m^3/ha`), overrides with emergency watering below critical wilting point, and delays watering when rainfall covers the deficit.
   - **Stage-Adjusted Fertilization**: Calculates N-P-K deficits scaled by crop growth stage (`germination`, `vegetative`, `flowering`, `ripening`) and defers application when heavy rain risks nutrient leaching.
   - **Soil pH & Pest Control**: Flags acidic/alkaline soil corrections and combines pest index with temperature/humidity disease risk.
   - **Explainability**: Every action includes priority, dosage, and human-readable reasoning plus a `0-100` Field Health Score.
4. **Interactive Web Dashboard (`smart_agri_agent/dashboard.py`)**: Built-in local HTTP server with real-time sensor sliders and a 7-day simulation table.

## Quick Start

Run all unit tests:
```bash
python -m unittest discover -s tests -v
```

Run a 5-day simulation from the CLI:
```bash
python main.py --scenario drought --days 5
```

Try other preset scenarios (`default`, `drought`, `rain_smart`, `pest_outbreak`) or export JSON:
```bash
python main.py --scenario rain_smart --json
```

Launch the interactive web dashboard:
```bash
python main.py --web --port 8080
```
