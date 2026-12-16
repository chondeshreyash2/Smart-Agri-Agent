"""Field sensor telemetry data model and environment simulator."""

from dataclasses import dataclass, replace
import random
from typing import Optional


@dataclass
class FieldState:
    """Snapshot of field sensor readings and short-term weather forecast."""

    crop: str = "wheat"
    growth_stage: str = "vegetative"
    day: int = 1
    soil_moisture: float = 42.0       # % volumetric water content
    soil_ph: float = 6.5              # pH (0-14)
    nitrogen: float = 95.0            # mg/kg
    phosphorus: float = 48.0          # mg/kg
    potassium: float = 45.0           # mg/kg
    temperature_c: float = 24.0       # Ambient temperature in Celsius
    humidity_pct: float = 62.0        # Relative humidity (%)
    rain_forecast_mm: float = 0.0     # Expected rainfall in next 24h (mm)
    pest_index: float = 0.2           # Normalized pest pressure (0.0 to 1.0)


class EnvironmentSimulator:
    """Simulates daily soil/weather dynamics and applies agent interventions."""

    def __init__(self, seed: Optional[int] = 42):
        self._rng = random.Random(seed)

    def step(
        self,
        state: FieldState,
        irrigation_mm: float = 0.0,
        fertilizer_npk: tuple[float, float, float] = (0.0, 0.0, 0.0),
        pesticide_applied: bool = False,
    ) -> FieldState:
        """Advance the field state by one day after applying agent actions."""
        # Weather for the next day
        temp = round(max(8.0, min(42.0, state.temperature_c + self._rng.uniform(-2.5, 2.5))), 1)
        humidity = round(max(20.0, min(95.0, state.humidity_pct + self._rng.uniform(-8.0, 8.0))), 1)
        actual_rain = state.rain_forecast_mm * self._rng.uniform(0.7, 1.2)
        next_forecast = round(max(0.0, self._rng.choice([0.0, 0.0, 0.0, 4.0, 12.0, 22.0])), 1)

        # Evapotranspiration loss increases with temperature and decreases with humidity
        evap_pct = max(1.5, (temp - 10.0) * 0.28 * (1.0 - humidity / 150.0))
        moisture_gain = (irrigation_mm + actual_rain) * 0.75
        new_moisture = round(max(5.0, min(95.0, state.soil_moisture - evap_pct + moisture_gain)), 1)

        # Daily nutrient uptake + fertilizer addition
        uptake_factor = 1.2 if state.growth_stage in ("vegetative", "flowering") else 0.7
        add_n, add_p, add_k = fertilizer_npk
        new_n = round(max(0.0, state.nitrogen - 2.5 * uptake_factor + add_n), 1)
        new_p = round(max(0.0, state.phosphorus - 1.2 * uptake_factor + add_p), 1)
        new_k = round(max(0.0, state.potassium - 1.5 * uptake_factor + add_k), 1)

        # Pest dynamics: warm & humid weather increases pest pressure unless treated
        if pesticide_applied:
            new_pest = round(max(0.05, state.pest_index * 0.25), 2)
        else:
            climate_risk = 0.06 if (temp > 25.0 and humidity > 70.0) else -0.02
            new_pest = round(max(0.0, min(1.0, state.pest_index + climate_risk + self._rng.uniform(-0.03, 0.05))), 2)

        return replace(
            state,
            day=state.day + 1,
            soil_moisture=new_moisture,
            nitrogen=new_n,
            phosphorus=new_p,
            potassium=new_k,
            temperature_c=temp,
            humidity_pct=humidity,
            rain_forecast_mm=next_forecast,
            pest_index=new_pest,
        )
