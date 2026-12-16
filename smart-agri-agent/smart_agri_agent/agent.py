"""Core Smart Agriculture Decision-Making Agent."""

from dataclasses import dataclass, field
from typing import List, Tuple

from .crops import CropProfile, get_crop_profile
from .sensors import FieldState


@dataclass
class ActionRecommendation:
    """A single actionable decision produced by the agent."""

    category: str       # e.g., "Irrigation", "Fertilization", "Soil pH", "Pest Control"
    action: str         # Short imperative action
    priority: str       # "CRITICAL", "HIGH", "MEDIUM", "LOW", "NONE"
    reason: str         # Explainable rationale
    amount: str = ""    # Optional quantitative dosage/volume


@dataclass
class DecisionReport:
    """Complete decision output for a given FieldState."""

    day: int
    crop: str
    growth_stage: str
    health_score: float
    irrigation_mm: float
    fertilizer_npk: Tuple[float, float, float]
    pesticide_applied: bool
    water_saved_mm: float
    actions: List[ActionRecommendation] = field(default_factory=list)

    def to_dict(self) -> dict:
        """Serialize report to a JSON-friendly dictionary."""
        return {
            "day": self.day,
            "crop": self.crop,
            "growth_stage": self.growth_stage,
            "health_score": self.health_score,
            "irrigation_mm": self.irrigation_mm,
            "fertilizer_npk": {
                "N": self.fertilizer_npk[0],
                "P": self.fertilizer_npk[1],
                "K": self.fertilizer_npk[2],
            },
            "pesticide_applied": self.pesticide_applied,
            "water_saved_mm": self.water_saved_mm,
            "actions": [
                {
                    "category": a.category,
                    "action": a.action,
                    "priority": a.priority,
                    "reason": a.reason,
                    "amount": a.amount,
                }
                for a in self.actions
            ],
        }


class SmartAgriAgent:
    """Rule- and utility-based autonomous decision-making agent for precision farming."""

    RAIN_OFFSET_THRESHOLD_MM = 8.0
    STAGE_NUTRIENT_MULTIPLIER = {
        "germination": 0.6,
        "vegetative": 1.0,
        "flowering": 1.15,
        "ripening": 0.4,
    }

    def decide(self, state: FieldState) -> DecisionReport:
        """Analyze FieldState and return a prioritized DecisionReport."""
        profile = get_crop_profile(state.crop)
        actions: List[ActionRecommendation] = []

        irrigation_mm, water_saved_mm, irr_action = self._decide_irrigation(state, profile)
        actions.append(irr_action)

        fert_npk, fert_action = self._decide_fertilization(state, profile)
        actions.append(fert_action)

        ph_action = self._decide_soil_ph(state, profile)
        if ph_action is not None:
            actions.append(ph_action)

        pesticide_applied, pest_action = self._decide_pest_control(state, profile)
        actions.append(pest_action)

        health_score = self._compute_health_score(state, profile)

        return DecisionReport(
            day=state.day,
            crop=profile.name,
            growth_stage=state.growth_stage,
            health_score=health_score,
            irrigation_mm=irrigation_mm,
            fertilizer_npk=fert_npk,
            pesticide_applied=pesticide_applied,
            water_saved_mm=water_saved_mm,
            actions=actions,
        )

    def _decide_irrigation(
        self, state: FieldState, profile: CropProfile
    ) -> Tuple[float, float, ActionRecommendation]:
        opt_low, opt_high = profile.moisture_range
        opt_mid = (opt_low + opt_high) / 2.0
        moisture = state.soil_moisture
        rain = state.rain_forecast_mm

        # Critical wilting override: irrigate even if rain is forecast
        if moisture <= profile.critical_moisture:
            deficit_pct = opt_low - moisture
            dose_mm = round(deficit_pct * profile.water_need_mm_per_pct, 1)
            return (
                dose_mm,
                0.0,
                ActionRecommendation(
                    category="Irrigation",
                    action="Irrigate immediately (Emergency)",
                    priority="CRITICAL",
                    amount=f"{dose_mm} mm ({dose_mm * 10:.0f} m^3/ha)",
                    reason=(
                        f"Soil moisture ({moisture}%) is at or below critical wilting "
                        f"threshold ({profile.critical_moisture}%)."
                    ),
                ),
            )

        if moisture < opt_low:
            # Check if expected rain will cover the deficit
            raw_needed_mm = round((opt_mid - moisture) * profile.water_need_mm_per_pct, 1)
            if rain >= self.RAIN_OFFSET_THRESHOLD_MM:
                effective_need = max(0.0, round(raw_needed_mm - rain * 0.75, 1))
                if effective_need < 3.0:
                    return (
                        0.0,
                        raw_needed_mm,
                        ActionRecommendation(
                            category="Irrigation",
                            action="Delay irrigation (Rain expected)",
                            priority="LOW",
                            amount="0 mm",
                            reason=(
                                f"Moisture ({moisture}%) is slightly below optimal ({opt_low}%), "
                                f"but {rain} mm rain forecast saves ~{raw_needed_mm} mm water."
                            ),
                        ),
                    )
                saved = round(raw_needed_mm - effective_need, 1)
                return (
                    effective_need,
                    saved,
                    ActionRecommendation(
                        category="Irrigation",
                        action="Apply reduced irrigation",
                        priority="MEDIUM",
                        amount=f"{effective_need} mm",
                        reason=(
                            f"Moisture ({moisture}%) is below optimal ({opt_low}%), partially "
                            f"offset by {rain} mm rain forecast (saved {saved} mm)."
                        ),
                    ),
                )

            return (
                raw_needed_mm,
                0.0,
                ActionRecommendation(
                    category="Irrigation",
                    action="Schedule irrigation",
                    priority="HIGH",
                    amount=f"{raw_needed_mm} mm ({raw_needed_mm * 10:.0f} m^3/ha)",
                    reason=f"Moisture ({moisture}%) is below optimal range ({opt_low}-{opt_high}%).",
                ),
            )

        if moisture > opt_high:
            return (
                0.0,
                0.0,
                ActionRecommendation(
                    category="Irrigation",
                    action="Halt irrigation & check drainage",
                    priority="MEDIUM",
                    amount="0 mm",
                    reason=f"Moisture ({moisture}%) exceeds upper optimal bound ({opt_high}%).",
                ),
            )

        return (
            0.0,
            0.0,
            ActionRecommendation(
                category="Irrigation",
                action="No irrigation needed",
                priority="NONE",
                amount="0 mm",
                reason=f"Moisture ({moisture}%) is within optimal range ({opt_low}-{opt_high}%).",
            ),
        )

    def _decide_fertilization(
        self, state: FieldState, profile: CropProfile
    ) -> Tuple[Tuple[float, float, float], ActionRecommendation]:
        mult = self.STAGE_NUTRIENT_MULTIPLIER.get(state.growth_stage.lower(), 1.0)
        target_n, target_p, target_k = (round(v * mult, 1) for v in profile.target_npk)

        def_n = max(0.0, round(target_n - state.nitrogen, 1))
        def_p = max(0.0, round(target_p - state.phosphorus, 1))
        def_k = max(0.0, round(target_k - state.potassium, 1))

        # Apply only if any nutrient is more than 15% below stage target
        apply_n = round(def_n * 0.5, 1) if def_n > target_n * 0.15 else 0.0
        apply_p = round(def_p * 0.5, 1) if def_p > target_p * 0.15 else 0.0
        apply_k = round(def_k * 0.5, 1) if def_k > target_k * 0.15 else 0.0

        if apply_n == 0.0 and apply_p == 0.0 and apply_k == 0.0:
            return (
                (0.0, 0.0, 0.0),
                ActionRecommendation(
                    category="Fertilization",
                    action="No fertilizer needed",
                    priority="NONE",
                    amount="0-0-0 NPK",
                    reason=f"NPK levels are adequate for the {state.growth_stage} stage.",
                ),
            )

        # Avoid leaching if heavy rain is imminent
        if state.rain_forecast_mm >= 18.0:
            return (
                (0.0, 0.0, 0.0),
                ActionRecommendation(
                    category="Fertilization",
                    action="Defer fertilization (Heavy rain risk)",
                    priority="MEDIUM",
                    amount="0-0-0 NPK",
                    reason=(
                        f"NPK deficit detected (N:{def_n}, P:{def_p}, K:{def_k} mg/kg), "
                        f"but {state.rain_forecast_mm} mm rain may cause nutrient leaching."
                    ),
                ),
            )

        priority = "HIGH" if max(def_n / max(target_n, 1), def_p / max(target_p, 1), def_k / max(target_k, 1)) > 0.35 else "MEDIUM"
        return (
            (apply_n, apply_p, apply_k),
            ActionRecommendation(
                category="Fertilization",
                action="Apply balanced NPK supplement",
                priority=priority,
                amount=f"+{apply_n} N / +{apply_p} P / +{apply_k} K (mg/kg)",
                reason=(
                    f"Deficits vs {state.growth_stage} targets: "
                    f"N={def_n}, P={def_p}, K={def_k} mg/kg."
                ),
            ),
        )

    def _decide_soil_ph(
        self, state: FieldState, profile: CropProfile
    ) -> ActionRecommendation | None:
        ph_low, ph_high = profile.ph_range
        if state.soil_ph < ph_low:
            return ActionRecommendation(
                category="Soil pH",
                action="Apply agricultural lime",
                priority="MEDIUM",
                amount="1.5 - 2.0 t/ha",
                reason=f"Soil pH ({state.soil_ph}) is acidic for {profile.name} (optimal {ph_low}-{ph_high}).",
            )
        if state.soil_ph > ph_high:
            return ActionRecommendation(
                category="Soil pH",
                action="Apply elemental sulfur / organic compost",
                priority="MEDIUM",
                amount="0.5 - 1.0 t/ha",
                reason=f"Soil pH ({state.soil_ph}) is alkaline for {profile.name} (optimal {ph_low}-{ph_high}).",
            )
        return None

    def _decide_pest_control(
        self, state: FieldState, profile: CropProfile
    ) -> Tuple[bool, ActionRecommendation]:
        # Combine observed pest index with fungal/insect weather risk
        weather_risk = 0.0
        if state.humidity_pct >= 75.0 and state.temperature_c >= 24.0:
            weather_risk = 0.2
        composite_risk = min(1.0, round(state.pest_index + weather_risk, 2))

        if composite_risk >= 0.70:
            return (
                True,
                ActionRecommendation(
                    category="Pest Control",
                    action="Apply targeted bio-pesticide treatment",
                    priority="CRITICAL",
                    amount="Standard foliar dose",
                    reason=(
                        f"Composite pest/disease risk is high ({composite_risk:.2f}; "
                        f"pest_index={state.pest_index}, humidity={state.humidity_pct}%)."
                    ),
                ),
            )
        if composite_risk >= 0.45:
            return (
                False,
                ActionRecommendation(
                    category="Pest Control",
                    action="Deploy traps & scout field",
                    priority="MEDIUM",
                    amount="Visual inspection",
                    reason=(
                        f"Moderate pest/disease risk ({composite_risk:.2f}). "
                        f"Monitor {profile.name} canopy closely."
                    ),
                ),
            )
        return (
            False,
            ActionRecommendation(
                category="Pest Control",
                action="Routine monitoring",
                priority="NONE",
                amount="None",
                reason=f"Low pest/disease risk ({composite_risk:.2f}).",
            ),
        )

    def _compute_health_score(self, state: FieldState, profile: CropProfile) -> float:
        """Compute a 0-100 overall crop/field health index."""
        score = 100.0
        opt_m_low, opt_m_high = profile.moisture_range
        if state.soil_moisture < opt_m_low:
            score -= min(30.0, (opt_m_low - state.soil_moisture) * 1.2)
        elif state.soil_moisture > opt_m_high:
            score -= min(20.0, (state.soil_moisture - opt_m_high) * 0.8)

        ph_low, ph_high = profile.ph_range
        if state.soil_ph < ph_low:
            score -= min(15.0, (ph_low - state.soil_ph) * 10.0)
        elif state.soil_ph > ph_high:
            score -= min(15.0, (state.soil_ph - ph_high) * 10.0)

        t_n, t_p, t_k = profile.target_npk
        npk_ratio = (
            min(1.0, state.nitrogen / t_n)
            + min(1.0, state.phosphorus / t_p)
            + min(1.0, state.potassium / t_k)
        ) / 3.0
        score -= (1.0 - npk_ratio) * 25.0

        score -= state.pest_index * 25.0
        return round(max(0.0, min(100.0, score)), 1)
