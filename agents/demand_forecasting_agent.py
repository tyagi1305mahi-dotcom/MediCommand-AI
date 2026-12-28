from collections import Counter
from datetime import timedelta

import numpy as np
import pandas as pd
from sklearn.linear_model import LinearRegression


class DemandForecastingAgent:
    name = "Demand Forecasting Agent"

    @staticmethod
    def _features(dates):
        index = np.arange(len(dates))
        weekday = np.array([date.weekday() for date in dates])
        return np.column_stack((index, np.sin(2 * np.pi * weekday / 7), np.cos(2 * np.pi * weekday / 7)))

    def run(self, data, horizon=7):
        visits = data["visits"]
        daily = Counter(visit["arrival_time"].date() for visit in visits)
        today = data["now"].date()
        history_dates = [today - timedelta(days=offset) for offset in range(44, -1, -1)]
        actual = np.array([daily.get(date, 0) for date in history_dates], dtype=float)
        if len(actual) >= 7 and actual.sum() > 0:
            model = LinearRegression().fit(self._features(history_dates), actual)
            future_dates = [today + timedelta(days=offset) for offset in range(1, horizon + 1)]
            future_features = np.column_stack((
                np.arange(len(history_dates), len(history_dates) + horizon),
                np.sin(2 * np.pi * np.array([date.weekday() for date in future_dates]) / 7),
                np.cos(2 * np.pi * np.array([date.weekday() for date in future_dates]) / 7),
            ))
            predictions = np.maximum(0, model.predict(future_features) * data["simulation"]["demand_multiplier"])
        else:
            future_dates = [today + timedelta(days=offset) for offset in range(1, horizon + 1)]
            predictions = np.full(horizon, float(actual.mean()) if actual.size else 0)
        department_counts = Counter(visit["department"] for visit in visits if visit["arrival_time"].date() >= today - timedelta(days=13))
        denominator = sum(department_counts.values()) or 1
        total_forecast = float(np.mean(predictions))
        forecast_by_department = {name: round(total_forecast * count / denominator, 1) for name, count in department_counts.items()}
        peak_index = int(np.argmax(predictions)) if len(predictions) else 0
        history = [{"date": date.isoformat(), "arrivals": int(value), "kind": "Historical"} for date, value in zip(history_dates, actual)]
        forecast = [{"date": date.isoformat(), "arrivals": round(float(value), 1), "kind": "Forecast"} for date, value in zip(future_dates, predictions)]
        return {
            "history": history,
            "forecast": forecast,
            "department_forecast": forecast_by_department,
            "mean_daily_forecast": round(float(np.mean(predictions)), 1) if len(predictions) else 0,
            "peak_date": future_dates[peak_index].isoformat() if future_dates else "",
            "peak_demand": round(float(predictions[peak_index]), 1) if len(predictions) else 0,
            "method": "Scikit-learn linear regression with weekday seasonality",
            "limitations": "Estimates use a small simulated visit history and are not guaranteed; they are not clinical forecasts.",
            "alerts": [{
                "title": "Forecast demand may exceed routine capacity",
                "description": f"Estimated mean daily arrivals are {round(float(np.mean(predictions)), 1)} across the next {horizon} days.",
                "department": "Hospital-wide",
                "severity": "Medium",
            }] if data["simulation"]["demand_multiplier"] > 1.15 else [],
            "recommendations": ["Review the estimated peak date against local operational plans; forecasts are advisory estimates only."],
        }
