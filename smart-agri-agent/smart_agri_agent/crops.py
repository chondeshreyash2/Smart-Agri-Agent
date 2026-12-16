"""Crop agronomic profiles and optimal environmental thresholds."""

from dataclasses import dataclass
from typing import Dict, Tuple


@dataclass(frozen=True)
class CropProfile:
    """Agronomic thresholds for a specific crop."""

    name: str
    moisture_range: Tuple[float, float]  # Optimal volumetric soil moisture (%)
    critical_moisture: float             # Wilting threshold (%)
    ph_range: Tuple[float, float]        # Optimal soil pH
    temp_range: Tuple[float, float]      # Optimal ambient temp (C)
    target_npk: Tuple[float, float, float]  # Target N, P, K (mg/kg)
    water_need_mm_per_pct: float         # Liters/m^2 (mm) needed per 1% moisture deficit


CROPS: Dict[str, CropProfile] = {
    "wheat": CropProfile(
        name="Wheat",
        moisture_range=(40.0, 65.0),
        critical_moisture=25.0,
        ph_range=(6.0, 7.5),
        temp_range=(15.0, 25.0),
        target_npk=(120.0, 60.0, 50.0),
        water_need_mm_per_pct=1.2,
    ),
    "rice": CropProfile(
        name="Rice",
        moisture_range=(65.0, 85.0),
        critical_moisture=45.0,
        ph_range=(5.5, 7.0),
        temp_range=(20.0, 32.0),
        target_npk=(140.0, 50.0, 60.0),
        water_need_mm_per_pct=1.8,
    ),
    "tomato": CropProfile(
        name="Tomato",
        moisture_range=(50.0, 70.0),
        critical_moisture=32.0,
        ph_range=(6.0, 6.8),
        temp_range=(18.0, 29.0),
        target_npk=(130.0, 70.0, 120.0),
        water_need_mm_per_pct=1.4,
    ),
    "maize": CropProfile(
        name="Maize",
        moisture_range=(45.0, 70.0),
        critical_moisture=28.0,
        ph_range=(5.8, 7.2),
        temp_range=(18.0, 30.0),
        target_npk=(150.0, 65.0, 80.0),
        water_need_mm_per_pct=1.3,
    ),
}

GROWTH_STAGES = ("germination", "vegetative", "flowering", "ripening")


def get_crop_profile(crop_name: str) -> CropProfile:
    """Return the CropProfile for a crop name (case-insensitive)."""
    key = crop_name.strip().lower()
    if key not in CROPS:
        available = ", ".join(sorted(CROPS.keys()))
        raise ValueError(f"Unknown crop '{crop_name}'. Available crops: {available}")
    return CROPS[key]
