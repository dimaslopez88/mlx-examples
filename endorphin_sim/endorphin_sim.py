"""Endorphin-optimization simulation.

Estimates how long a person should spend on two activities in a single day to
*maximize endogenous beta-endorphin release while staying inside safe limits*:

  1. Sunbathing  (UV-triggered beta-endorphin from skin keratinocytes)
  2. Zone-2 cardio (exercise-induced beta-endorphin / "runner's high")

Defaults model a healthy 27-year-old man in Cadiz, Spain on June 21
(summer solstice -> peak annual UV).

This is a back-of-the-envelope physiological model, NOT medical advice.
The numbers are grounded in published dosimetry / exercise-physiology ranges,
but individual response varies a lot. Don't burn, don't overtrain.

References (ranges used below):
  - UV Index -> erythemal irradiance: E_ery [W/m^2] = UVI / 40   (WHO/WMO).
  - 1 Standard Erythema Dose (SED) = 100 J/m^2.
  - Minimal Erythema Dose (MED), skin type III ~ 300 J/m^2 (~3 SED).
  - UV induces beta-endorphin in keratinocytes (Fell et al., Cell 2014;
      Slominski et al.) -> benefit scales with sub-erythemal UV dose.
  - Exercise beta-endorphin rises with sustained moderate work, climbing
      through ~45-60 min, with cortisol/fatigue dominating well beyond that
      (Goldfarb & Jamurtas 1997; Schwarz & Kindermann 1992).
"""

from __future__ import annotations

import math
from dataclasses import dataclass


# --------------------------------------------------------------------------- #
# 1. SUNBATHING
# --------------------------------------------------------------------------- #

# Diurnal UV-Index curve for Cadiz on ~21 June (clear sky).
# Cadiz is at ~36.5 N; on the solstice solar noon UVI reaches ~9-10.
# Solar noon in summer (CEST) is ~14:25 local. We approximate the curve as a
# cosine of the sun's elevation, peaking at UVI ~9.5.
UVI_PEAK = 9.5
SOLAR_NOON_HOUR = 14.4  # local clock time (CEST) of max sun elevation
DAY_HALF_WIDTH = 7.0    # hours from noon to ~zero UV (sunrise/sunset spread)

# Skin / dose constants.
SED_J_PER_M2 = 100.0           # 1 Standard Erythema Dose
MED_SKIN_TYPE_III = 300.0      # J/m^2, fair-to-olive Mediterranean skin
# Stay this fraction of an MED to remain firmly sub-erythemal (no burn) while
# still getting a strong endorphin / vitamin-D stimulus.
SAFE_DOSE_FRACTION = 0.6


def uv_index(hour: float) -> float:
    """Clear-sky UV Index at a given local clock hour for Cadiz, 21 June."""
    x = (hour - SOLAR_NOON_HOUR) / DAY_HALF_WIDTH
    if abs(x) >= 1.0:
        return 0.0
    # Sun-elevation-like curve; raised to a power to sharpen the midday peak.
    return UVI_PEAK * max(0.0, math.cos(x * math.pi / 2)) ** 1.6


def erythemal_irradiance(uvi: float) -> float:
    """Erythemally weighted irradiance [W/m^2] from UV Index."""
    return uvi / 40.0


def safe_sun_minutes(hour: float) -> float:
    """Minutes of exposure at `hour` to reach SAFE_DOSE_FRACTION * MED."""
    irr = erythemal_irradiance(uv_index(hour))
    if irr <= 0:
        return math.inf
    target_dose = SAFE_DOSE_FRACTION * MED_SKIN_TYPE_III  # J/m^2
    seconds = target_dose / irr
    return seconds / 60.0


def minutes_to_burn(hour: float) -> float:
    """Minutes at `hour` to reach 1 MED (onset of sunburn)."""
    irr = erythemal_irradiance(uv_index(hour))
    if irr <= 0:
        return math.inf
    return (MED_SKIN_TYPE_III / irr) / 60.0


# --------------------------------------------------------------------------- #
# 2. ZONE-2 CARDIO
# --------------------------------------------------------------------------- #

@dataclass
class Person:
    age: int = 27
    resting_hr: int = 60


def max_hr(age: int) -> float:
    """Tanaka et al. (2001): more accurate than 220-age."""
    return 208 - 0.7 * age


def zone2_hr_range(p: Person) -> tuple[float, float]:
    """Zone 2 as 60-70% of heart-rate reserve (Karvonen)."""
    hrr = max_hr(p.age) - p.resting_hr
    low = p.resting_hr + 0.60 * hrr
    high = p.resting_hr + 0.70 * hrr
    return low, high


def endorphin_vs_duration(minutes: float) -> float:
    """Relative beta-endorphin stimulus from a Zone-2 bout of `minutes`.

    Model: a sustained sub-threshold effort accrues endorphin slowly, rising
    through ~45-60 min (saturating logistic), then a fatigue/cortisol penalty
    grows for very long sessions. Output is an arbitrary 0..~1 score whose
    PEAK marks the recommended duration.
    """
    # Saturating rise (half-max around ~35 min, plateau by ~55-60 min).
    rise = 1.0 / (1.0 + math.exp(-(minutes - 35.0) / 9.0))
    # Diminishing-returns / fatigue penalty for going long at low intensity
    # (rising cortisol, glycogen depletion). Starts to bite past ~55 min, so
    # the net curve peaks in the literature's ~50-60 min sweet spot.
    fatigue = max(0.0, (minutes - 55.0)) * 0.006
    return rise - fatigue


# --------------------------------------------------------------------------- #
# Optimization helpers
# --------------------------------------------------------------------------- #

def best_sun_window() -> tuple[float, float]:
    """Pick the lower-UV 'golden' window (morning or late afternoon) that lets
    you get a meaningful but safe dose without midday burn risk.

    We scan the day and return the (hour, safe-minutes) where safe exposure is
    long enough to be relaxing (>= 20 min) but UV is still moderate (UVI 3-6),
    which is the sweet spot for endorphin/vitamin-D with minimal burn risk.
    """
    best = None
    h = 8.0
    while h <= 20.0:
        uvi = uv_index(h)
        mins = safe_sun_minutes(h)
        if 3.0 <= uvi <= 6.0 and mins >= 20.0:
            # Prefer the longest comfortable safe window.
            if best is None or mins > best[1]:
                best = (h, mins)
        h += 0.25
    if best is None:
        # Fallback: the time with the longest finite safe window under UVI 7.
        candidates = []
        h = 8.0
        while h <= 20.0:
            if uv_index(h) <= 7.0:
                candidates.append((h, safe_sun_minutes(h)))
            h += 0.25
        best = max(candidates, key=lambda t: t[1])
    return best


def best_cardio_duration() -> float:
    minutes = 1.0
    best_m, best_v = 1.0, -1.0
    while minutes <= 120.0:
        v = endorphin_vs_duration(minutes)
        if v > best_v:
            best_v, best_m = v, minutes
        minutes += 1.0
    return best_m


# --------------------------------------------------------------------------- #
# Report
# --------------------------------------------------------------------------- #

def fmt_hour(h: float) -> str:
    hh = int(h)
    mm = int(round((h - hh) * 60))
    return f"{hh:02d}:{mm:02d}"


def main() -> None:
    p = Person(age=27, resting_hr=60)

    print("=" * 64)
    print("ENDORPHIN-OPTIMIZATION SIM  -  man, 27 yo  -  Cadiz, 21 June")
    print("=" * 64)

    # ---- Sun ----
    noon_uvi = uv_index(SOLAR_NOON_HOUR)
    burn_noon = minutes_to_burn(SOLAR_NOON_HOUR)
    sun_hour, sun_minutes = best_sun_window()

    print("\n[1] SUNBATHING (UV-triggered beta-endorphin)")
    print(f"  Peak UV Index (~{fmt_hour(SOLAR_NOON_HOUR)}): {noon_uvi:.1f}  "
          f"(VERY HIGH -> burn in ~{burn_noon:.0f} min unprotected)")
    print(f"  Recommended window: ~{fmt_hour(sun_hour)} "
          f"(UVI ~{uv_index(sun_hour):.1f})")
    print(f"  Safe duration there: ~{sun_minutes:.0f} min "
          f"(target {int(SAFE_DOSE_FRACTION*100)}% of a sunburn dose)")
    print( "  How to do it: split skin exposure, no sunscreen for the dose,")
    print( "  then cover up / SPF. Avoid the 13:00-17:00 peak for long stays.")

    # ---- Cardio ----
    z_low, z_high = zone2_hr_range(p)
    cardio_min = best_cardio_duration()

    print("\n[2] ZONE-2 CARDIO (exercise-induced beta-endorphin)")
    print(f"  Max HR (Tanaka): {max_hr(p.age):.0f} bpm")
    print(f"  Zone-2 target HR: {z_low:.0f}-{z_high:.0f} bpm "
          f"(60-70% HR reserve)")
    print(f"  Optimal bout: ~{cardio_min:.0f} min "
          f"(endorphin curve peaks here, before fatigue penalty)")
    print( "  In Cadiz heat: run/ride/swim early AM or after sunset, hydrate.")

    # ---- Endorphin-vs-duration table for cardio ----
    print("\n  Cardio endorphin curve (relative score):")
    for m in (15, 30, 45, 60, 75, 90):
        bar = "#" * int(endorphin_vs_duration(m) * 40)
        print(f"    {m:3d} min | {endorphin_vs_duration(m):.2f} {bar}")

    # ---- Bottom line ----
    print("\n" + "-" * 64)
    print("BOTTOM LINE (today, to maximize endogenous endorphins safely):")
    print(f"  * Sun   : ~{sun_minutes:.0f} min around {fmt_hour(sun_hour)} "
          "(morning) or the mirror window ~19:00.")
    print(f"  * Cardio: ~{cardio_min:.0f} min in Zone 2 "
          f"({z_low:.0f}-{z_high:.0f} bpm), in the cool hours.")
    print("  Stack them: cardio first (warm, glowing), then easy sun -> the")
    print("  two endorphin sources add up without burn or overtraining.")
    print("-" * 64)
    print("Not medical advice. Don't burn; don't overtrain.")


if __name__ == "__main__":
    main()
