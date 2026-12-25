# Zippto Night Owl: project rules for Claude Code

Goal: decide whether Zippto's night delivery (00:00 to 04:00 IST) is worth keeping, and prove it with clean numbers.
The cleaning, margin, 12 answers and dashboard are built and checked. Do not rewrite them. How they were built: `docs/method.md`.
Compare every number you produce with `docs/check_numbers.md` and `docs/answers.md`. If one differs, stop and tell me.

## Facts about this dataset
- 3,40,249 raw rows, 3 Aug to 22 Nov 2026. Night orders start 28 Sep 2026.
- `source_system = legacy_pos` rows are UTC and end in Z. `app` rows are IST.
- Refund rows have status REFUNDED, negative gmv and an order_id ending in -R. Remove -R to find the original order.
- Net revenue = 22% of (GMV - discount) + delivery fee (cost_sheet.json). It is NOT GMV minus discount.
- Night store cost: Rs 2,300 per night for each of the 16 night-enabled stores (4 per city).
- Delivery fee at night: 0 for the free_delivery group, 25 for control. Day: 15 for everyone.
- Promised time: 15 minutes at night, 10 in the day. Never compare the two on-time rates without saying this.

## How to work
- Follow my stages in order. Stop only where I wrote STOP.
- Keep code simple: short functions, plain names, a comment for the reason. I must be able to explain every line.
- Never guess what a column means. Read the README or data dictionary in the dataset. If it is not there, ask me.
- Never type a number by hand into the report, memo or dashboard. Every number comes from a saved query result.
- Never edit files in `data/raw/`.
- When you are wrong and I or a check catches it, add an entry to `docs/ai_log.md`: what you said, how it was caught, the fix, and the effect on the numbers. Only log real mistakes.
- Explain each result to me in plain English. I will be questioned on it.

## Tools
DuckDB (SQL), Python (pandas, scipy, statsmodels), Streamlit + Plotly for the dashboard.

## Folder layout
```
data/raw/                original files, not committed
data/clean/              parquet files the dashboard reads (made by build.py)
build.py                 cleans, builds margin, prints the 12 answers
sql/                     01_clean.sql, 02_margin.sql, questions/q01 to q12
notebooks/experiment.py  experiment statistics
tests/recheck_pandas.py  separate recalculation of the 12 answers
app/metrics.py           all dashboard maths, shared with the tests
app/streamlit_app.py     page layout only
tests/checks.py          number checks (2 seconds)
tests/check_page.py      opens the page and tries every filter (add: filters, or drill)
docs/method.md           how cleaning and margin were built
docs/answers.md          answer table with queries
docs/check_numbers.md    correct numbers to check against
docs/report.md, cfo_memo.md, ai_log.md   TO BUILD
```

## Fixed definitions (from the brief)
- Night = placed 00:00:00 to 03:59:59 IST. 04:00:00 is day. Everything else is day.
- Since launch = placed on or after 2026-09-28 00:00 IST.
- Work on cleaned, delivered orders only.
- Net GMV = GMV minus refunds.
- AOV = GMV / orders.
- Contribution margin = net revenue after discounts, minus rider, packaging and night store cost, including store-nights with no orders.

## Experiment
- Unit is the ASSIGNED USER. Users with zero night orders stay in with a value of 0. Dividing by only the users who ordered is wrong.
- Check first: users in both groups, users assigned twice, assigned users missing from the customer table, assignment dates after launch.
- Randomisation: chi-square test on group sizes against the planned split. Compare the groups on city, sign-up date and orders before launch.
- Primary metric: night orders per assigned user (Q12). Secondary: conversion (share with at least 1 night order), orders per converted user, AOV, margin per assigned user.
- Confidence intervals: 95%, resampling users (bootstrap) or Welch's t-test on user-level data. Two-proportion test for conversion. Never treat orders as independent rows. Give an interval for the % lift too.
- AOV and orders per converted user compare only people who chose to order, so they are not a clean randomised comparison. Say so.
- Margin: count the cost of the free delivery itself. Store cost is fixed, so compare groups on margin BEFORE night store cost, then show the full version beside it.
- Novelty: lift by week since launch with intervals, plus a test of whether the lift shrinks over time. Leave out incomplete weeks.
- Check day orders too: did free delivery create new orders or only move day orders to night?
- State what could make the result wrong.

## Checks that must pass
Run before every commit: `python tests/checks.py`, `python tests/check_page.py filters`, `python tests/check_page.py drill`.
- Raw rows minus all removals = clean rows.
- One row per order_id in the clean table.
- Night + day = total, for orders, GMV, refunds and margin.
- City totals = overall total.
- No timestamps outside the 16 weeks after conversion.
- Orders by hour look sensible after the UTC fix. Plot before and after.
- Total night store cost in the margin table = nights x stores x cost from the cost sheet.
- Dashboard totals with no filter = answers.md.

## Dashboard
- Colours: amber = night, blue = day, on every chart, the report included.
- KPI row: orders, GMV, AOV, margin per order, repeat rate, on-time %.
- Filters: city, hour band, week, experiment group. Drill-down: city to store to hour.
- Repeat rate must be recalculated from customers for each filter. Never average percentages.
- Empty store-nights must still count when a city or week filter is on. When a filter splits a store-night (experiment group), show margin before store cost and label it.

## Public repo
- No names, phone numbers, emails or addresses in committed files. No API keys. Use Streamlit secrets.
