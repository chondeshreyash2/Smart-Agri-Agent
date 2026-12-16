"""Unit tests for the Smart Agriculture Decision-Making Agent."""

import unittest

from smart_agri_agent.agent import SmartAgriAgent
from smart_agri_agent.crops import get_crop_profile
from smart_agri_agent.sensors import EnvironmentSimulator, FieldState


class TestSmartAgriAgent(unittest.TestCase):
    def setUp(self) -> None:
        self.agent = SmartAgriAgent()

    def test_emergency_irrigation_below_critical_moisture(self) -> None:
        state = FieldState(crop="wheat", soil_moisture=20.0, rain_forecast_mm=15.0)
        report = self.agent.decide(state)
        self.assertGreater(report.irrigation_mm, 0.0)
        irr = next(a for a in report.actions if a.category == "Irrigation")
        self.assertEqual(irr.priority, "CRITICAL")

    def test_rain_aware_irrigation_delay(self) -> None:
        state = FieldState(crop="wheat", soil_moisture=38.0, rain_forecast_mm=20.0)
        report = self.agent.decide(state)
        self.assertEqual(report.irrigation_mm, 0.0)
        self.assertGreater(report.water_saved_mm, 0.0)

    def test_npk_deficit_triggers_fertilization(self) -> None:
        state = FieldState(
            crop="maize",
            growth_stage="vegetative",
            nitrogen=40.0,
            phosphorus=20.0,
            potassium=25.0,
            rain_forecast_mm=0.0,
        )
        report = self.agent.decide(state)
        n, p, k = report.fertilizer_npk
        self.assertGreater(n, 0.0)
        self.assertGreater(p, 0.0)
        self.assertGreater(k, 0.0)

    def test_heavy_rain_defers_fertilization(self) -> None:
        state = FieldState(
            crop="wheat",
            nitrogen=40.0,
            phosphorus=20.0,
            potassium=20.0,
            rain_forecast_mm=22.0,
        )
        report = self.agent.decide(state)
        self.assertEqual(report.fertilizer_npk, (0.0, 0.0, 0.0))

    def test_pest_outbreak_triggers_spray(self) -> None:
        state = FieldState(
            crop="rice",
            temperature_c=28.0,
            humidity_pct=82.0,
            pest_index=0.55,
        )
        report = self.agent.decide(state)
        self.assertTrue(report.pesticide_applied)
        pest = next(a for a in report.actions if a.category == "Pest Control")
        self.assertEqual(pest.priority, "CRITICAL")

    def test_unknown_crop_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            get_crop_profile("pineapple")

    def test_closed_loop_simulation_improves_dry_field(self) -> None:
        sim = EnvironmentSimulator(seed=7)
        state = FieldState(crop="wheat", soil_moisture=22.0, nitrogen=60.0)
        initial_health = self.agent.decide(state).health_score
        for _ in range(5):
            report = self.agent.decide(state)
            state = sim.step(
                state,
                irrigation_mm=report.irrigation_mm,
                fertilizer_npk=report.fertilizer_npk,
                pesticide_applied=report.pesticide_applied,
            )
        final_health = self.agent.decide(state).health_score
        self.assertGreater(final_health, initial_health)


if __name__ == "__main__":
    unittest.main()
