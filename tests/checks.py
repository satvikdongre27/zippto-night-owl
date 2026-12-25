"""All the number checks from CLAUDE.md. Run build.py first, then: python tests/checks.py

Prints PASS or FAIL for each check. Ends with an error if anything failed.
The dashboard page itself is tested in tests/check_page.py.
"""
import json
import re
import sys
from pathlib import Path
import duckdb
import numpy as np
from pypdf import PdfReader
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parents[1]
sys.path[:0] = [str(ROOT / "app"), str(ROOT)]
import metrics as m

db = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)
failed = []


def check(name, passed, detail=""):
    print("PASS" if passed else "FAIL", "|", name, "|", detail)
    if not passed:
        failed.append(name)


def one(sql):
    """Run a query that returns a single number."""
    return db.sql(sql).fetchall()[0][0]


# ---------- 1. Cleaning ----------
print("\nCLEANING")
raw = one("select count(*) from raw")
duplicates = raw - one("select count(*) from dedup")
tests = one("select count(*) from dedup where is_test")
refunds = one("select count(*) from dedup where not is_test and status = 'REFUNDED'")
cancelled = one("select count(*) from dedup where not is_test and status = 'CANCELLED'")
clean = one("select count(*) from orders")
check("Raw rows minus all removals = clean rows", raw - duplicates - tests - refunds - cancelled == clean,
      f"{raw} - {duplicates} - {tests} - {refunds} - {cancelled} = {clean}")
check("One row per order_id", one("select count(distinct order_id) from orders") == clean)
check("Joins did not change the row count", one("select count(*) from order_margin") == clean)
check("Every refund found its original order", one("select count(*) from orders where refund_amount > 0") == refunds)
first, last = db.sql("select min(placed_ist), max(placed_ist) from orders").fetchall()[0]
check("All orders fall inside the 16 weeks", str(first) >= "2026-08-03" and str(last) < "2026-11-23", f"{first} to {last}")

# The app rows were always in IST. After the fix, the UTC rows should follow the same daily pattern.
share = """select hour({time}) as hour, 100.0 * count(*) / sum(count(*)) over () as pct
           from orders o join raw r using (raw_row) where r.created_at {like} '%Z' group by 1 order by 1"""
app_rows = db.sql(share.format(time="placed_ist", like="not like")).df().set_index("hour").pct
before = db.sql(share.format(time="placed_ist - interval 330 minute", like="like")).df().set_index("hour").pct
after = db.sql(share.format(time="placed_ist", like="like")).df().set_index("hour").pct
gap_before = app_rows.sub(before, fill_value=0).abs().max()
gap_after = app_rows.sub(after, fill_value=0).abs().max()
check("UTC fix makes the hours line up", gap_after < 0.5 < gap_before,
      f"biggest gap in any hour: {gap_before:.1f} points before, {gap_after:.1f} after")

fig, axes = plt.subplots(1, 2, figsize=(10, 3.4), sharey=True)
for ax, fixed, name in [(axes[0], before, "Before the fix"), (axes[1], after, "After the fix")]:
    ax.plot(app_rows.reindex(range(24), fill_value=0), color="#b3b9c6", lw=5, label="App rows (always India time)")
    ax.plot(fixed.reindex(range(24), fill_value=0), color="#1d2230", lw=1.6, label="Old POS rows (stored in UTC)")
    ax.set(title=name, xlabel="Hour of the day", xticks=range(0, 24, 4), ylim=(0, 11))
    ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("% of orders")
axes[0].legend(frameon=False, fontsize=8, loc="upper left")
(ROOT / "docs" / "charts").mkdir(exist_ok=True)
fig.savefig(ROOT / "docs" / "charts" / "utc_fix.png", dpi=200, bbox_inches="tight")

# ---------- 2. Totals add up ----------
print("\nTOTALS")
orders, cost, users = m.load()
launch_weeks = sorted(cost.week.unique())
o, c = m.pick(orders, weeks=launch_weeks), m.pick(cost, weeks=launch_weeks)
total = m.summarise(o, c, ["all"]).loc["All"]
time = m.summarise(o, c, ["time"])
city = m.summarise(o, c, ["city"])
city_time = m.summarise(o, c, ["city", "time"])
hour = m.summarise(o, c, ["order_hour"])
store = m.summarise(o, c, ["store_id"])
week = m.summarise(o, c, ["week"])
for column in ["orders", "gmv", "refunds", "margin"]:
    parts = {"night + day": time, "cities": city, "hours": hour, "stores": store, "weeks": week}
    good = all(abs(table[column].sum() - total[column]) < 0.01 for table in parts.values())
    check(f"{column}: night + day, cities, hours, stores and weeks each add up to the total", good, f"{total[column]:.2f}")

sheet = json.loads((ROOT / "data" / "raw" / "cost_sheet.json").read_text())
nights = one("select count(distinct order_date) from orders where since_launch")
night_stores = one("select count(*) from stores where night_enabled")
expected = nights * night_stores * sheet["night_store_cost_per_store_per_night_inr"]
check("Night store cost = nights x stores x cost sheet", abs(total.store_cost - expected) < 0.01,
      f"{nights} x {night_stores} x {sheet['night_store_cost_per_store_per_night_inr']:.0f} = {expected:.0f}")

# Pretend one store had no orders for a whole week. Its cost must still be counted.
one_store = o.store_id == "SBEN00"
pretend = m.summarise(o[~(one_store & (o.week == launch_weeks[0]))], c, ["store_id"])
check("Store cost still counts when a store has no orders", pretend.store_cost["SBEN00"] == store.store_cost["SBEN00"])

# ---------- 3. Dashboard numbers match the answer table ----------
print("\nDASHBOARD TOTALS MATCH docs/answers.md")
answers = (ROOT / "docs" / "answers.md").read_text()


def matches(question, name, *numbers):
    """Each number must appear in that question's row of the answer table (commas ignored)."""
    row = re.search(rf"^\| {question} \|.*$", answers, re.M).group().replace(",", "")
    check(f"Q{question} {name}", all(number in row for number in numbers), ", ".join(numbers))


night, day = time.loc["Night"], time.loc["Day"]
matches(1, "delivered orders, all 16 weeks", str(len(orders)))
matches(2, "net GMV by city", *[f"{name} ₹{value:.2f}" for name, value in city.net_gmv.items()])
matches(3, "night share of orders", f"{100 * night.orders / total.orders:.2f}%", f"{night.orders:.0f} of {total.orders:.0f}")
matches(4, "average order value", f"Night **₹{night.aov:.2f}", f"day **₹{day.aov:.2f}")
matches(5, "on-time", f"Night **{night.on_time:.2f}%", f"day **{day.on_time:.2f}%")
matches(6, "margin per order", f"Night **{m.rupees(night.margin_per_order)}", f"day **+{m.rupees(day.margin_per_order)}")
worst = city_time.xs("Night", level="time").margin_per_order
matches(7, "worst night city", f"**{worst.idxmin()} {m.rupees(worst.min())}", *[f"{x:.2f}" for x in worst.drop(worst.idxmin())])
matches(8, "night repeat rate", f"{night.repeat_rate:.2f}%")
matches(9, "refund rate", *[f"{name} **{100 * r.refunds / r.gmv:.2f}%" for name, r in [("Night", night), ("day", day)]])
per_user = o[o.is_night].groupby("experiment_group").size() / users.experiment_group.value_counts()
matches(10, "duplicate rows removed", str(duplicates))
matches(11, "UTC rows", str(one("select count(*) from raw where created_at like '%Z'")))
matches(12, "night orders per assigned user", f"{per_user.free_delivery:.4f}", f"{per_user.control:.4f}",
        f"{100 * (per_user.free_delivery / per_user.control - 1):.2f}%")
lift = m.weekly_lift(orders, users)
weekly_text = ", ".join(f"{x:+.1f}" for x in lift.lift)
check("Weekly free-delivery lift matches docs/check_numbers.md",
      weekly_text in (ROOT / "docs" / "check_numbers.md").read_text(), weekly_text)

# ---------- 4. "Test the decision" panel ----------
print("\nTEST THE DECISION")
saved = json.loads((ROOT / "docs" / "results" / "numbers.json").read_text())


def in_table(name, *columns):
    """Every city's row in this report table must hold the numbers the panel works out."""
    plain = re.sub("[₹,+]", "", saved[name])
    return all(f"| {place} |" in plain and all(f" {column[place]} " in plain.split(f"| {place} |")[1].split("\n")[0] + " " for column in columns)
               for place in columns[0].index)


two = "{:.2f}".format
now = m.try_decision(orders, cost, users)
check("Panel with every switch off = today's night margin", np.allclose(now.margin_per_order.sort_values(), worst.sort_values()),
      ", ".join(now.margin_per_order.map(two)))
ended = m.try_decision(orders, cost, users, end_free=True)
check("Panel without free delivery = report table", in_table("what_if_table", ended.margin_per_order.map(two), ended.total.map("{:.0f}".format)),
      ", ".join(ended.margin_per_order.map(two)))
final = m.try_decision(orders, cost, users, end_free=True, charge_fee=True, stop_losing=True)
check("Panel with the fee = report table", in_table("late_fee_table", final.margin_per_order.map(two)[m.FEE_CITIES]),
      ", ".join(final.margin_per_order.map(two)[m.FEE_CITIES]))
check("Orders needed in the panel, rounded up = pass marks in the memo",
      all(np.ceil(final.needed[place]) == float(saved[f"pass_{place.lower()}"]) for place in ["Mumbai", "Gurugram", "Hyderabad"]))
check("Panel stops only the cities the memo expects to fail", list(final.index[final.stopped]) == ["Gurugram", "Hyderabad"])
limit = float(saved["late_fee_limit"].strip("%")) / 100
fee_total = lambda lost: m.try_decision(orders, cost, users, True, True, lost).total[m.FEE_CITIES].sum()
check("The fee stops paying at about the limit in the memo", fee_total(limit - 0.01) > ended.total[m.FEE_CITIES].sum() > fee_total(limit + 0.01),
      saved["late_fee_limit"])

# ---------- 5. Report and forecast ----------
print("\nREPORT")
import make_report as report
docs, results = ROOT / "docs", ROOT / "docs" / "results"
numbers = json.loads((results / "numbers.json").read_text())
known = re.sub("[₹+,]", "", answers + (docs / "check_numbers.md").read_text())
check("Report text = template filled with the saved numbers",
      report.fill(docs / "report_template.md", numbers) == (docs / "report.md").read_text())
memo = report.fill(docs / "memo_template.md", numbers)
check("Memo text = template filled with the saved numbers", memo == (docs / "cfo_memo.md").read_text())
evidence = memo.split("## Evidence")[1].split("## Risks")[0]
check("Memo has exactly 3 pieces of evidence", len(re.findall(r"^\d\. ", evidence, re.M)) == 3)
pages = len(re.findall(rb"/Type\s*/Page\b", (docs / "cfo_memo.pdf").read_bytes()))
check("Memo PDF is one page", pages == 1, f"{pages} page")
count = lambda name: len(PdfReader(docs / name).pages)
check("One PDF holds the memo and the full report", count("memo_and_report.pdf") == count("cfo_memo.pdf") + count("report.pdf"),
      f"{count('memo_and_report.pdf')} pages")
check("PDF links are web addresses, not folders on one computer",
      not any(b"file:///" in (docs / name).read_bytes() for name in ["report.pdf", "cfo_memo.pdf", "memo_and_report.pdf"]))
night_row = re.sub("₹", "", numbers["band_table"].splitlines()[2])
check("Night margins by city match Q6 and Q7", all(f"{value:.2f}" in night_row for value in [*worst, night.margin_per_order]), night_row)


def all_known(name):
    """Every number in this part of the report must already be in answers.md or check_numbers.md."""
    text = re.sub("[₹+,]", "", re.sub(r"^\|[^|]*\|", "|", numbers[name], flags=re.M))        # the first column is only a label
    values = re.findall(r"-?\d+\.?\d*", text)
    strange = [v for v in values if not re.search(rf"(?<![\d.]){re.escape(v.lstrip('-'))}(?!\d|\.\d)", known)]
    return not strange, f"{len(values)} numbers" + (f", not found: {strange}" if strange else "")


for name in ["clean_orders", "duplicates", "exact_copies", "hidden_copies", "utc_wrong", "refunds_wrong", "night_margin",
             "day_margin", "night_refund_margin", "night_full_refund_margin", "lift", "lift_low", "lift_high",
             "margin_drop", "total_margin_drop", "day_orders_table"]:
    good, detail = all_known(name)
    check(f"Report number is in the checked list: {name}", good, numbers[name] if len(numbers[name]) < 20 else detail)

forecast = report.pd.read_csv(results / "forecast.csv", parse_dates=["night"])
test = report.pd.read_csv(results / "forecast_test.csv", index_col="name").value
check("Forecast covers the 28 nights after the last order", len(forecast) == 28
      and (forecast.night.iloc[0] - report.pd.Timestamp(last).normalize()).days == 1 and forecast.night.is_unique)
check("Forecast method beat 'same as last week' on the hidden weeks", float(test.miss_average) < float(test.miss_last_week),
      f"missed by {float(test.miss_average):.1f} against {float(test.miss_last_week):.1f} orders a night")

print(f"\n{len(failed)} failed" if failed else "\nAll checks passed")
sys.exit(1 if failed else 0)
