# Exeter Bike Share & E-Scooter Feasibility Analysis

Using two years of Transport for London cycle hire data (18.35 million trips) as a proxy dataset to help Exeter City Council scope a bike and e-scooter share scheme, this project asks not just "what does the data show" but "what decision should this evidence support, and how confident should we be in it."

**[Read the full report (PDF/DOCX)](https://github.com/ajose-folashade/exeter-bike-share-feasibility-analysis/blob/main/Exeter_Bike_Share_Report.pdf)** · **[Interactive dashboard](https://github.com/ajose-folashade/exeter-bike-share-feasibility-analysis/blob/main/Exeter%20Bike%20Share%20%26%20E-Scooter%20Feasibility%20Analysis.pbix)** · Built with Python, Excel, Power BI

---

## The Business Problem

Exeter City Council is considering whether to commit capital and operating budget to a bike and e-scooter share scheme. No comparable scheme currently exists in Exeter, so this project uses London's mature, large-scale TfL cycle hire system as a proxy to surface the behavioural patterns, peak timing, weekday/weekend contrast, seasonality, most likely to transfer to a smaller city, while being explicit about where London's scale and demographics won't.

The question this analysis answers isn't "what are the demand patterns in London." It's: **where and when should Exeter commit limited resources, and what evidence would justify the investment?**

## Business Questions

1. How does bike share usage vary by hour of the day?
2. How does usage differ between weekdays and weekends?
3. How does bike share usage change across months and seasons?

## Approach

| Stage | What was done |
|---|---|
| **Data** | 54 monthly trip-level CSVs from the TfL open data portal, May 2023–May 2025 (18,350,242 raw records) |
| **Cleaning** | Standardised fields, parsed two mixed date formats, audited for missing values and duplicates, filtered invalid trip durations (under 1 minute or over 24 hours, including a small number of negative durations from logging faults). Net: 100,267 records removed (0.55%) |
| **Descriptive analysis** | Daily, hourly, and trip-duration statistics; bike type split |
| **Modelling** | Regression of hourly demand against time-of-day, weekend, and month (see below, this wasn't a straight line to a final model) |
| **Ethics & governance** | AREA framework (Anticipate, Reflect, Engage, Act) applied to public mobility data, plus a concrete governance proposal for the council (data ownership, retention, access tiers, review cadence) |
| **Reporting** | Full written report with strategic recommendations; interactive Power BI dashboard |

## Key Findings

- **A clear double commuter peak**: demand rises sharply from 06:00, peaks at 08:00–09:00, dips through midday, and peaks again at 17:00–18:00, before falling to a low between 02:00–05:00.
- **Weekday and weekend demand differ in shape, not just volume**: weekday usage shows two sharp spikes; weekend usage is flatter with a sustained midday plateau, consistent with leisure rather than commute-driven trips.
- **Strong seasonality**: an 86.7% swing between the June 2023 peak (878,145 trips) and the December 2023 trough (470,285 trips).
- **Short trips dominate**: median trip duration of 13 minutes, with classic bikes accounting for 88.8% of trips against 11.2% for e-bikes.

## A Note on Model Selection

The first model I built was a polynomial regression (`Hour + Hour²`) on the reasoning that demand is "non-linear across the day." It ran without errors and produced a plausible-looking chart. It also performed *worse* than simply predicting the historical average for each hour, RMSE of 654 versus a 497 baseline.

The reason was structural, not a tuning issue: a quadratic curve can only ever produce one peak, but commuter demand has two. No amount of refitting fixes a wrong-shaped curve. Switching to a categorical hour specification (23 indicator variables instead of a continuous polynomial term) raised R² from 0.434 to 0.721 and beat the baseline by 7.6%.

I'm including this in the README rather than burying it, because catching it was the actual analytical work. Anyone can fit a model and report whatever R² comes out; the useful skill is checking it against something simpler before trusting it.

## Strategic Recommendations

| # | Recommendation | Priority | Resourcing | Evidence strength |
|---|---|---|---|---|
| 1 | Increase bike availability at universities, transport hubs and workplaces ahead of peak windows; rebalance during off-peak hours | High | Medium | Strong, direct from hourly demand pattern |
| 2 | Introduce weekend-specific pricing to capture leisure-driven demand rather than a single weekday-calibrated model | Medium | Low | Moderate, weekend pattern inferred from London, not yet observed locally |
| 3 | Plan seasonal fleet/staffing variation; expand capacity in summer, schedule maintenance in autumn/winter | Medium | Medium–High | Strong, but should be revisited after one full Exeter seasonal cycle |

All three are framed as pilot-stage recommendations. The analysis is strong enough to justify piloting; it's not, on its own, strong enough to justify a full citywide rollout, and the report says so explicitly.

## Ethical Considerations & Governance

Public mobility data can reveal individual routines even with names removed, repeated trips between the same two points are themselves identifying, and that risk is *higher* in a smaller city like Exeter, where far fewer riders share each route than in London. The full report applies the AREA framework to this risk and proposes a concrete governance structure for the council: named data ownership, time-bound retention, tiered access, and a quarterly review cadence, plus an honest acknowledgement that governance has a real staffing cost, not a free add-on.

## Limitations

- Stations are treated as uniform across the city; this is the weakest assumption in the model, since Exeter's decision is precisely about *where* to place a small number of hubs.
- Residuals show non-normality and autocorrelation (Durbin-Watson 0.533), meaning reported p-values are likely more precise-looking than they should be.
- The model doesn't yet include an Hour × Weekend interaction, despite visible shape differences between the two, a deliberate scope decision flagged as the clearest next extension.
- London's scale (~8.8M, 2021 Census) is roughly 67 times Exeter's (~130,700), so absolute volumes should not be scaled down arithmetically; only the behavioural *shape* is assumed to transfer.

## Tech Stack

`Python` (pandas, statsmodels, matplotlib) for data cleaning and modelling · `Power BI` for the interactive dashboard · `R` was used in an earlier iteration and replaced for the reasons above

## Repository Structure
