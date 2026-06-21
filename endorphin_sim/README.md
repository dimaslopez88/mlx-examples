# Endorphin-optimization sim

A tiny physiological model that estimates how long to spend on two activities
in one day to **maximize endogenous β-endorphin release while staying safe**:

1. **Sunbathing** — UV triggers β-endorphin in skin keratinocytes.
2. **Zone-2 cardio** — sustained moderate exercise raises β-endorphin.

Defaults model a healthy **27-year-old man in Cádiz, Spain on June 21**
(summer solstice → peak annual UV).

## Run

```bash
python3 endorphin_sim.py
```

## What it does

- **Sun:** builds a clear-sky UV-Index curve for Cádiz on the solstice
  (peak UVI ≈ 9.5), converts it to erythemal dose (`E = UVI/40` W/m²,
  1 SED = 100 J/m², MED skin-type III ≈ 300 J/m²), and finds a *golden*
  morning/evening window where you can get ~60% of a sunburn dose — strong
  endorphin/vitamin-D stimulus, no burn. It also reports the ~21 min
  midday burn limit so you know what to avoid.
- **Cardio:** computes max HR (Tanaka: `208 − 0.7·age`) and the Zone-2 HR band
  (60–70% of heart-rate reserve, Karvonen), then maximizes an
  endorphin-vs-duration curve (saturating rise + fatigue/cortisol penalty)
  that peaks around the literature's ~50–60 min sweet spot.

## Result for the default profile

| Activity | Recommendation |
|---|---|
| Sun | ~38 min around 09:45 (UVI ≈ 3), or the mirror window ~19:00 |
| Zone-2 cardio | ~60 min at 137–150 bpm, in the cool hours |

> ⚠️ This is a back-of-the-envelope model grounded in published ranges, **not
> medical advice**. Individual response varies. Don't burn; don't overtrain.
