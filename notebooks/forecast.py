"""Forecast night orders for the 4 weeks after 22 November 2026. Run: python notebooks/forecast.py

The idea: night orders are almost flat, so the forecast is the average of the most recent nights.
  Step 1. Choose how many nights to average, using weeks 1 to 6 only.
  Step 2. Test it on weeks 7 and 8, which it has not seen, against "same as last week".
  Step 3. Use the winner on all 8 weeks to forecast the next 4.
Only 8 weeks of night data exist, so this is a short-term estimate and not a long-term one.
"""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).parents[1]
RESULTS = ROOT / "docs" / "results"
AHEAD = 28                                                   # 4 weeks of nights to forecast


def nightly_orders():
    """One number per night since launch: how many night orders were delivered."""
    orders = pd.read_parquet(ROOT / "data" / "clean" / "orders.parquet", columns=["order_date", "is_night"])
    nights = orders[orders.is_night].groupby("order_date").size()
    nights.index = pd.to_datetime(nights.index)
    return nights


def recent_average(past, days, window):
    """Every future night gets the average of the last few nights."""
    return np.full(days, past[-window:].mean())


def same_as_last_week(past, days):
    """Next Monday = last Monday, next Tuesday = last Tuesday, and so on."""
    return np.resize(past[-7:], days)


def miss(actual, guess):
    """On average, how many orders per night was the guess wrong by?"""
    return np.abs(actual - guess).mean()


def choose_window(past):
    """Try 1, 2, 3 and 4 weeks. Each time, hide 2 weeks inside `past` and see which window predicts them best."""
    scores = {}
    for window in (7, 14, 21, 28):
        misses = [miss(past[cut:cut + 14], recent_average(past[:cut], 14, window))
                  for cut in range(28, len(past) - 13, 7)]
        scores[window] = np.mean(misses)
    return min(scores, key=scores.get), scores


def likely_range(past, window):
    """How far one night, and the 4-week total, can move just from normal ups and downs (95%)."""
    spread = past[-window:].std(ddof=1)
    t = stats.t.ppf(0.975, window - 1)
    one_night = t * spread * np.sqrt(1 + 1 / window)         # a night's own noise + doubt about the average
    total = t * spread * np.sqrt(AHEAD + AHEAD ** 2 / window)
    return one_night, total


def main():
    nights = nightly_orders()
    all_nights = nights.to_numpy()
    seen, hidden = all_nights[:42], all_nights[42:]          # weeks 1 to 6, and weeks 7 and 8

    # Step 1 and 2: choose on the seen weeks, test on the hidden weeks
    window, scores = choose_window(seen)
    average_guess, simple_guess = recent_average(seen, 14, window), same_as_last_week(seen, 14)
    band, _ = likely_range(seen, window)
    test = {
        "window_nights": window,
        "miss_average": miss(hidden, average_guess),
        "miss_last_week": miss(hidden, simple_guess),
        "total_actual": hidden.sum(),
        "total_average": average_guess.sum(),
        "total_last_week": simple_guess.sum(),
        "nights_inside_range": int((np.abs(hidden - average_guess) <= band).sum()),
        "weekday_p": stats.f_oneway(*[seen[day::7] for day in range(7)]).pvalue,
    }
    use_average = test["miss_average"] < test["miss_last_week"]
    test["winner"] = f"average of the last {window} nights" if use_average else "same as last week"

    # Step 3: the real forecast, from all 8 weeks
    guess = recent_average(all_nights, AHEAD, window) if use_average else same_as_last_week(all_nights, AHEAD)
    band, total_band = likely_range(all_nights, window)
    dates = pd.date_range(nights.index[-1] + pd.Timedelta(days=1), periods=AHEAD)
    forecast = pd.DataFrame({"night": dates.date, "weekday": dates.day_name(), "forecast": guess,
                             "low": guess - band, "high": guess + band}).round(1)
    test.update(total_forecast=guess.sum(), total_low=guess.sum() - total_band, total_high=guess.sum() + total_band)

    RESULTS.mkdir(parents=True, exist_ok=True)
    forecast.to_csv(RESULTS / "forecast.csv", index=False)
    pd.Series(test, name="value").rename_axis("name").to_csv(RESULTS / "forecast_test.csv")

    print("Average miss per night inside weeks 1 to 6:", {f"{w} nights": round(s, 1) for w, s in scores.items()})
    print(pd.Series(test).to_string())
    print(forecast.to_string(index=False))


if __name__ == "__main__":
    main()
