import pandas as pd
import numpy as np
import glob
import os

os.chdir(r"C:\Users\HP\Documents\University of Exeter\Topics in Business Analytics")
print("Working directory is now:", os.getcwd())

folder = r"C:\Users\HP\Documents\University of Exeter\Topics in Business Analytics\tfl_cycle_data_r"

files = glob.glob(os.path.join(folder, "*.csv"))
print(f"Found {len(files)} files")

dfs = []
for i, f in enumerate(files, 1):
    df = pd.read_csv(f, dtype=str)
    dfs.append(df)
    print(f"[{i}/{len(files)}] loaded {os.path.basename(f)} — {df.shape[0]} rows")

print("Combining all files...")
exeter = pd.concat(dfs, ignore_index=True)
print(exeter.shape)
print(exeter.columns.tolist())

exeter.to_pickle("exeter_raw.pkl")

# clean column names: lower case, spaces to underscores, drop punctuation
exeter.columns = (
    exeter.columns
    .str.strip()
    .str.lower()
    .str.replace(r"[^\w\s]", "", regex=True)
    .str.replace(r"\s+", "_", regex=True)
)
print(exeter.columns.tolist())

# parse dates: detect which format each row uses, then parse accordingly
def parse_mixed_dates(col):
    is_slash_format = col.str.contains("/", na=False)
    parsed = pd.Series(pd.NaT, index=col.index, dtype="datetime64[ns]")
    parsed.loc[is_slash_format] = pd.to_datetime(
        col[is_slash_format], format="%d/%m/%Y %H:%M", errors="coerce"
    )
    parsed.loc[~is_slash_format] = pd.to_datetime(
        col[~is_slash_format], format="%Y-%m-%d %H:%M", errors="coerce"
    )
    return parsed

exeter["start_date"] = parse_mixed_dates(exeter["start_date"])
exeter["end_date"] = parse_mixed_dates(exeter["end_date"])

print("Missing start_date after parsing:", exeter["start_date"].isna().sum())
print("Missing end_date after parsing:", exeter["end_date"].isna().sum())
print(exeter[["start_date", "end_date"]].dtypes)

# stage 3: data quality audit + feature engineering
print("Missing values per column:")
print(exeter.isna().sum())

print("\nDuplicate trip IDs:", exeter["number"].duplicated().sum())

exeter["trip_duration_min"] = (exeter["end_date"] - exeter["start_date"]).dt.total_seconds() / 60
exeter["date"] = exeter["start_date"].dt.date
exeter["year"] = exeter["start_date"].dt.year
exeter["month"] = exeter["start_date"].dt.to_period("M").dt.to_timestamp()
exeter["weekday"] = exeter["start_date"].dt.day_name().str[:3]
exeter["hour"] = exeter["start_date"].dt.hour
exeter["weekend"] = exeter["weekday"].isin(["Sat", "Sun"]).astype(int)

def time_band(hour):
    if 5 <= hour < 10:
        return "AM peak"
    elif 10 <= hour < 16:
        return "Interpeak"
    elif 16 <= hour < 19:
        return "PM peak"
    elif 19 <= hour < 23:
        return "Evening"
    else:
        return "Overnight"

exeter["time_band"] = exeter["hour"].apply(time_band)

print("\ntrip_duration_min summary:")
print(exeter["trip_duration_min"].describe())

# stage 4: filter invalid trips
before_count = len(exeter)

exeter_clean = exeter[
    (exeter["trip_duration_min"] >= 1) &
    (exeter["trip_duration_min"] <= 24 * 60) &
    (exeter["start_station"].notna()) &
    (exeter["end_station"].notna())
].copy()

after_count = len(exeter_clean)
removed = before_count - after_count
pct_removed = removed / before_count * 100

print(f"Rows before filtering: {before_count:,}")
print(f"Rows after filtering: {after_count:,}")
print(f"Rows removed: {removed:,} ({pct_removed:.2f}%)")

# stage 4b: restrict to the May 2023 – May 2025 window, matching the original analysis
exeter_2yr = exeter_clean[
    (exeter_clean["start_date"] >= "2023-05-01") &
    (exeter_clean["start_date"] < "2025-06-01")
].copy()

print(f"Rows after date range filter: {len(exeter_2yr):,}")

# stage 5: descriptive statistics
daily_demand = exeter_2yr.groupby("date").size().reset_index(name="demand")
print("Daily hires summary:")
print(f"  mean:   {daily_demand['demand'].mean():.0f}")
print(f"  median: {daily_demand['demand'].median():.0f}")
print(f"  std:    {daily_demand['demand'].std():.0f}")
print(f"  min:    {daily_demand['demand'].min()}")
print(f"  max:    {daily_demand['demand'].max()}")

print("\nTrip duration summary (minutes):")
print(f"  mean:   {exeter_2yr['trip_duration_min'].mean():.1f}")
print(f"  median: {exeter_2yr['trip_duration_min'].median():.1f}")
print(f"  std:    {exeter_2yr['trip_duration_min'].std():.1f}")

print("\nBike model split (%):")
print((exeter_2yr["bike_model"].value_counts(normalize=True) * 100).round(1))

# stage 6: aggregation tables for the three business questions

# Q1: hourly demand
hourly_demand = exeter_2yr.groupby("hour").size().reset_index(name="demand")
print("Hourly demand:")
print(hourly_demand)

# Q2: weekday vs weekend, hourly average
exeter_2yr["day_type"] = np.where(exeter_2yr["weekend"] == 1, "Weekend", "Weekday")
hourly_avg = (
    exeter_2yr.groupby(["day_type", "date", "hour"])
    .size()
    .reset_index(name="trips")
    .groupby(["day_type", "hour"])["trips"]
    .mean()
    .reset_index(name="avg_trips")
)
print("\nHourly average, weekday vs weekend:")
print(hourly_avg)

# Q3: monthly usage
monthly_usage = exeter_2yr.groupby("month").size().reset_index(name="trips")
print("\nMonthly usage:")
print(monthly_usage)

import statsmodels.formula.api as smf

import matplotlib.pyplot as plt

NAVY = "#1F4E79"
ORANGE = "#ED7D31"
GRAY = "#A6A6A6"

plt.style.use("seaborn-v0_8-whitegrid")

# Figure 1: daily hires
daily_demand.to_csv("daily_demand.csv", index=False)
plt.figure(figsize=(10, 4))
plt.plot(daily_demand["date"], daily_demand["demand"], linewidth=0.7, color=NAVY)
plt.title("Daily Bike Hires (2023–2025)")
plt.xlabel("Date"); plt.ylabel("Number of Hires")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig("fig1_daily_hires.png", dpi=150)
plt.close()

# Figure 2: trip duration distribution
plt.figure(figsize=(6, 5))
plt.hist(exeter_2yr["trip_duration_min"], bins=range(0, 65, 2), color=NAVY, edgecolor="white")
plt.title("Distribution of Trip Durations")
plt.xlabel("Trip Duration (minutes)"); plt.ylabel("Number of Trips")
plt.tight_layout()
plt.savefig("fig2_trip_duration.png", dpi=150)
plt.close()

# Figure 3: bike type split
bike_pct = exeter_2yr["bike_model"].value_counts(normalize=True) * 100
plt.figure(figsize=(5, 5))
plt.pie(bike_pct, labels=bike_pct.index, autopct="%1.1f%%", colors=[NAVY, ORANGE])
plt.title("Percentage of Trips by Bike Type")
plt.tight_layout()
plt.savefig("fig3_bike_type.png", dpi=150)
plt.close()

# Figure 4: hourly demand
plt.figure(figsize=(6, 5))
plt.plot(hourly_demand["hour"], hourly_demand["demand"], marker="o", color=NAVY)
plt.title("Bike Share Usage by Hour of the Day")
plt.xlabel("Hour of Day"); plt.ylabel("Number of Trips")
plt.xticks(range(0, 24))
plt.tight_layout()
plt.savefig("fig4_hourly_demand.png", dpi=150)
plt.close()

# Figure 5: weekday vs weekend
plt.figure(figsize=(6, 5))
colors = {"Weekday": NAVY, "Weekend": ORANGE}
for label, grp in hourly_avg.groupby("day_type"):
    plt.plot(grp["hour"], grp["avg_trips"], label=label, color=colors[label])
plt.title("Hourly Trips: Weekday vs Weekend")
plt.xlabel("Hour of Day"); plt.ylabel("Average Trips")
plt.legend(title="Day Type")
plt.tight_layout()
plt.savefig("fig5_weekday_weekend.png", dpi=150)
plt.close()

# Figure 6: monthly usage
plt.figure(figsize=(8, 4))
plt.plot(monthly_usage["month"], monthly_usage["trips"], marker="o", color=NAVY)
plt.title("Monthly Bike Share Usage")
plt.xlabel("Month"); plt.ylabel("Number of Trips")
plt.xticks(rotation=45)
plt.tight_layout()
plt.savefig("fig6_monthly_usage.png", dpi=150)
plt.close()

print("Saved all 6 figures")

# stage 7: build the regression dataset and fit the model
hourly_trips = (
    exeter_2yr.groupby(["date", "hour", "weekend"])
    .size()
    .reset_index(name="trips")
)
hourly_trips["month_cat"] = pd.to_datetime(hourly_trips["date"]).dt.month.astype(str)

print("Regression dataset shape:", hourly_trips.shape)
print(hourly_trips.head())

model = smf.ols(
    "trips ~ hour + I(hour**2) + weekend + C(month_cat)",
    data=hourly_trips
).fit()

print(model.summary())

import numpy as np
import matplotlib.pyplot as plt
from scipy import stats

# stage 8: model diagnostics
predictions = model.predict(hourly_trips)
residuals = hourly_trips["trips"] - predictions
rmse = np.sqrt((residuals**2).mean())
print(f"RMSE: {rmse:.1f} trips")

plt.figure(figsize=(8, 5))
plt.scatter(predictions, residuals, alpha=0.1, s=5)
plt.axhline(0, color="red", linestyle="--")
plt.xlabel("Fitted values")
plt.ylabel("Residuals")
plt.title("Residuals vs Fitted")
plt.savefig("residuals_vs_fitted.png", dpi=150, bbox_inches="tight")
plt.close()

plt.figure(figsize=(6, 6))
stats.probplot(residuals, dist="norm", plot=plt)
plt.title("Q-Q Plot of Residuals")
plt.savefig("qq_plot.png", dpi=150, bbox_inches="tight")
plt.close()

print("Saved residuals_vs_fitted.png and qq_plot.png in your project folder")

# naive baseline: hourly mean only, no other predictors
baseline_pred = hourly_trips.groupby("hour")["trips"].transform("mean")
baseline_rmse = np.sqrt(((hourly_trips["trips"] - baseline_pred) ** 2).mean())
print(f"Naive baseline RMSE (hourly mean only): {baseline_rmse:.1f}")
print(f"Polynomial model RMSE: {rmse:.1f}")
print(f"Improvement over baseline: {(1 - rmse / baseline_rmse) * 100:.1f}%")

# stage 9: corrected model — hour as categorical instead of a quadratic curve
model2 = smf.ols(
    "trips ~ C(hour) + weekend + C(month_cat)",
    data=hourly_trips
).fit()
print(model2.summary())

predictions2 = model2.predict(hourly_trips)
residuals2 = hourly_trips["trips"] - predictions2
rmse2 = np.sqrt((residuals2 ** 2).mean())
print(f"\nCorrected model RMSE: {rmse2:.1f}")
print(f"Naive baseline RMSE: {baseline_rmse:.1f}")
print(f"Improvement over baseline: {(1 - rmse2 / baseline_rmse) * 100:.1f}%")

# stage 10: finalize diagnostics + pull the remaining report numbers

predictions2 = model2.predict(hourly_trips)
residuals2 = hourly_trips["trips"] - predictions2

plt.figure(figsize=(8, 5))
plt.scatter(predictions2, residuals2, alpha=0.1, s=5)
plt.axhline(0, color="red", linestyle="--")
plt.xlabel("Fitted values")
plt.ylabel("Residuals")
plt.title("Residuals vs Fitted (final model)")
plt.savefig("residuals_vs_fitted_final.png", dpi=150, bbox_inches="tight")
plt.close()

plt.figure(figsize=(6, 6))
stats.probplot(residuals2, dist="norm", plot=plt)
plt.title("Q-Q Plot of Residuals (final model)")
plt.savefig("qq_plot_final.png", dpi=150, bbox_inches="tight")
plt.close()

print("Saved residuals_vs_fitted_final.png and qq_plot_final.png")

# seasonal swing: summer peak vs winter trough
peak_month = monthly_usage.loc[monthly_usage["trips"].idxmax()]
trough_month = monthly_usage.loc[monthly_usage["trips"].idxmin()]
swing_pct = (peak_month["trips"] - trough_month["trips"]) / trough_month["trips"] * 100

print(f"\nPeak month: {peak_month['month']} — {peak_month['trips']:,} trips")
print(f"Trough month: {trough_month['month']} — {trough_month['trips']:,} trips")
print(f"Seasonal swing: {swing_pct:.1f}%")

# export the small aggregate tables only — not the raw trip-level data
hourly_demand.to_csv("hourly_demand.csv", index=False)
hourly_avg.to_csv("hourly_avg_weekday_weekend.csv", index=False)
monthly_usage.to_csv("monthly_usage.csv", index=False)
hourly_trips.to_csv("regression_dataset.csv", index=False)

with open("model_summary.txt", "w") as f:
    f.write(str(model2.summary()))

print("\nExported aggregate tables and model_summary.txt")