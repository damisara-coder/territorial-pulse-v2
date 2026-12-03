"""Synthetic monthly panel for the 8 provinces of Tanger-Tétouan-Al Hoceïma.

ALL VALUES ARE FICTITIOUS. They only exist so the analytics engine can be built
and tested before Person 1 delivers the real dataset. Every row carries
``is_synthetic = True`` and nothing generated here may be presented as a statistic.

The generator plants known "ground truth" events so every module can be checked:
  * a COVID-like shock (2020-03 → 2021) that alerts must detect;
  * official unemployment lags the latent economy by 2 months, so the
    alternative signals genuinely lead it (makes nowcasting testable);
  * a policy effect in Larache from 2023-01 (+ step) for policy evaluation;
  * a slow décrochage in Ouezzane from 2025-04 that alerts must flag;
  * publication lags: the latest official values are missing (NaN).
"""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

REGION = "Tanger-Tétouan-Al Hoceïma"

# id, name, fictitious population, latent base level, yearly slope, covid sensitivity,
# lights base, tourism base (monthly nights), unemployment base
PROVINCES = [
    ("TTA-01", "Tanger-Assilah", 1_270_000, 0.9, 0.10, 1.0, 22.0, 120_000, 11.0),
    ("TTA-02", "Fahs-Anjra", 80_000, 0.5, 0.12, 0.8, 9.0, 4_000, 12.0),
    ("TTA-03", "Tétouan", 600_000, 0.25, 0.05, 1.1, 11.0, 30_000, 13.0),
    ("TTA-04", "M'diq-Fnideq", 240_000, 0.2, 0.00, 1.6, 10.0, 40_000, 13.8),
    ("TTA-05", "Larache", 500_000, -0.15, 0.02, 0.9, 7.0, 15_000, 14.0),
    ("TTA-06", "Al Hoceïma", 400_000, -0.1, 0.01, 1.3, 6.0, 22_000, 14.5),
    ("TTA-07", "Chefchaouen", 450_000, -0.35, 0.03, 1.2, 4.0, 14_000, 15.5),
    ("TTA-08", "Ouezzane", 300_000, -0.45, 0.00, 0.8, 3.5, 3_000, 16.0),
]

POLICY = {"territory_id": "TTA-05", "start": "2023-01-01", "effect": 0.7}
DECROCHAGE = {"territory_id": "TTA-08", "start": "2025-04-01", "monthly_drop": 0.12}
LAST_DATE = "2025-10-01"


def _covid_shock(dates: pd.DatetimeIndex) -> np.ndarray:
    t = (dates.year - 2020) * 12 + dates.month - 3  # months since 2020-03
    shock = np.zeros(len(dates))
    hit = (t >= 0) & (t <= 3)
    shock[hit] = -1.2
    rec = (t > 3) & (t <= 21)
    shock[rec] = -1.2 * (1 - (t[rec] - 3) / 18)
    return shock


def generate_mock_panel(seed: int = 42, start: str = "2019-01-01", end: str = LAST_DATE) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    dates = pd.date_range(start, end, freq="MS")
    n = len(dates)
    covid = _covid_shock(dates)
    month = dates.month.to_numpy()
    summer = np.cos((month - 8) / 12 * 2 * np.pi)  # peak in August
    rows = []
    for pid, name, pop, base, slope, covid_s, lights0, tour0, unemp0 in PROVINCES:
        t_years = np.arange(n) / 12
        noise = np.zeros(n)
        for k in range(1, n):  # AR(1) idiosyncratic dynamics
            noise[k] = 0.7 * noise[k - 1] + rng.normal(0, 0.10)
        h = base + slope * t_years + covid_s * covid + noise
        if pid == POLICY["territory_id"]:
            k0 = dates.get_loc(pd.Timestamp(POLICY["start"]))
            ramp = np.clip((np.arange(n) - k0 + 1) / 6, 0, 1)
            h = h + POLICY["effect"] * ramp
        if pid == DECROCHAGE["territory_id"]:
            k0 = dates.get_loc(pd.Timestamp(DECROCHAGE["start"]))
            h = h - DECROCHAGE["monthly_drop"] * np.clip(np.arange(n) - k0 + 1, 0, None)
        h_lag2 = np.concatenate([[h[0], h[0]], h[:-2]])  # official labour stats react later

        pop_t = pop * (1.01 ** t_years)
        unemployment = unemp0 - 2.2 * (h_lag2 - base) + rng.normal(0, 0.12, n)
        lights = lights0 * np.exp(0.10 * h + 0.03 * summer + rng.normal(0, 0.02, n))
        tourism_shock = np.where(covid < 0, 1.5 * covid, 0)  # tourism hit harder
        nights = tour0 * np.exp(0.35 * h + 0.6 * summer + tourism_shock + rng.normal(0, 0.06, n))
        job_offers = rng.poisson(pop_t / 10_000 * 12.0 * np.exp(0.35 * h))
        creations = rng.poisson(pop_t / 10_000 * 0.9 * np.exp(0.25 * h))
        search = np.clip(55 + 9 * h + 4 * summer + rng.normal(0, 2, n), 0, 100)

        for k, d in enumerate(dates):
            rows.append(
                {
                    "territory_id": pid,
                    "territory_name": name,
                    "region": REGION,
                    "date": d,
                    "population": round(pop_t[k]),
                    "unemployment_rate": round(unemployment[k], 2),
                    "job_offers": int(job_offers[k]),
                    "business_creations": int(creations[k]),
                    "tourist_nights": round(nights[k]),
                    "night_lights": round(lights[k], 3),
                    "search_interest": round(search[k], 1),
                    "is_synthetic": True,
                }
            )
    df = pd.DataFrame(rows)
    # Publication lags: the most recent official figures are not yet published.
    last = pd.Timestamp(end)
    for col, lag in [("unemployment_rate", 3), ("business_creations", 2), ("tourist_nights", 2), ("night_lights", 1)]:
        df.loc[df["date"] > last - pd.DateOffset(months=lag), col] = np.nan
    # A few random holes to exercise missing-value handling.
    holes = rng.choice(len(df), size=12, replace=False)
    df.loc[holes, "search_interest"] = np.nan
    return df


def write_mock(path: str | Path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    df = generate_mock_panel()
    df.assign(date=df["date"].dt.strftime("%Y-%m-%d")).to_csv(path, index=False)
    return path


if __name__ == "__main__":
    out = write_mock(Path(__file__).resolve().parents[2] / "data" / "mock" / "mock_panel.csv")
    print(f"Synthetic panel written to {out}")
