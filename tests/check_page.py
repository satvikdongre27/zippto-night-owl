"""Opens the real dashboard page and tries every filter option. Run: python tests/check_page.py

Each number on the page must match the same number worked out by app/metrics.py,
and tests/checks.py proves that app/metrics.py matches docs/answers.md.

It refreshes the page about 65 times, which takes a minute. To save time, run the
two halves in two terminals: add the word filters, or the word drill, at the end.
"""
import itertools
import json
import sys
from pathlib import Path
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).parents[1]
sys.path.insert(0, str(ROOT / "app"))
import metrics as m

failed = []
part = sys.argv[1] if len(sys.argv) > 1 else "both"


def check(name, passed, detail=""):
    print("PASS" if passed else "FAIL", "|", name, "|", detail)
    if not passed:
        failed.append(name)


# The numbers we expect with no filter: all cities, all hours, since launch
orders, cost, users = m.load()
launch_weeks = sorted(cost.week.unique())
o = m.pick(orders, weeks=launch_weeks)
total = m.summarise(o, cost, ["all"]).loc["All"]
night, day = m.summarise(o, cost, ["time"]).loc[["Night", "Day"]].itertuples()
hour = m.summarise(o, cost, ["order_hour"])

page = AppTest.from_file(str(ROOT / "app" / "streamlit_app.py"), default_timeout=60).run()


def page_text():
    """The top row and the note under it. The title section is left out, because filters do not change it."""
    return " ".join(block.proto.body for block in page.get("html") if "class='kpis'" in block.proto.body
                    or "class='note'" in block.proto.body)


def title_text():
    return " ".join(block.proto.body for block in page.get("html") if 'class="hero"' in block.proto.body)


def top_row(row):
    """The six numbers as the page writes them."""
    return [m.commas(row.orders), m.short_rupees(row.gmv), m.rupees(row.aov), m.rupees(row.margin_per_order),
            f"{row.repeat_rate:.2f}%", f"{row.on_time:.2f}%"]


check("Page opens without an error", not page.exception)
charts = [json.loads(chart.proto.spec)["layout"] for chart in page.get("plotly_chart")]
check("No chart can be zoomed by mistake", len(charts) == 6 and all(
      chart["xaxis"]["fixedrange"] and chart["yaxis"]["fixedrange"] for chart in charts), f"{len(charts)} charts")
for name, row in [("night", night), ("day", day), ("both", total)]:
    check(f"Page with no filter shows the right {name} numbers", all(x in page_text() for x in top_row(row)), ", ".join(top_row(row)))
title_numbers = [m.rupees(-night.margin_per_order), m.rupees(day.margin_per_order), m.rupees(hour.margin_per_order.min())]
check("Title section shows the right numbers", all(x in title_text() for x in title_numbers), ", ".join(title_numbers))
check("Page states both delivery promises", "night promise is 15 minutes and the day promise is 10" in page_text())

group_code = {"Free delivery": "free_delivery", "Control (pays the fee)": "control"}
week_list = page.selectbox(key="week").options
for key in ["city", "band", "week", "group"] if part != "drill" else []:
    default = page.selectbox(key=key).value
    good = True
    options = [x for x in page.selectbox(key=key).options if x != default]
    for option in options:
        page.selectbox(key=key).set_value(option).run()
        weeks = launch_weeks
        if key == "week":
            position = week_list.index(option)          # 0 = since launch, 1 = all weeks, then one week each
            weeks = None if position == 1 else [position - 1]
        filters = dict(city=option if key == "city" else None, band=option if key == "band" else None, weeks=weeks)
        rows = m.pick(orders, group=group_code.get(option), **filters)
        costs = m.pick(cost, **filters)
        if key == "group":                              # store cost is left out and the label must say so
            costs = costs.head(0)
            good = good and "Margin per order, before store cost" in page_text()
        for _, row in m.summarise(rows, costs, ["time"]).iterrows():
            good = good and all(x in page_text() for x in top_row(row))
        good = good and not page.exception
    page.button[0].click().run()                        # Clear filters
    good = good and page.selectbox(key=key).value == default and len(page.button) == 0
    check(f"Filter '{key}' shows the right numbers, and clears", good, f"{len(options)} options tried")

good, shops_opened = True, 0
for name in sorted(orders.city.unique()) if part != "filters" else []:
    page.segmented_control(key="drill_city").set_value(name).run()
    for shop in page.segmented_control(key="drill_store").options:
        page.segmented_control(key="drill_store").set_value(shop).run()
        good = good and not page.exception
        shops_opened += 1
if part != "filters":
    check("Drill-down opens every city and every store", good, f"{shops_opened} stores opened")

good, choices = True, 0
for end_free, charge_fee, stop_losing in itertools.product([True, False], repeat=3) if part != "filters" else []:
    for name, value in [("end_free", end_free), ("charge_fee", charge_fee), ("stop_losing", stop_losing)]:
        page.toggle(key=name).set_value(value)
    page.run()
    if charge_fee:                                    # the slider only works while the fee is on
        page.slider(key="lost").set_value(20).run()
    t = m.try_decision(orders, cost, users, end_free, charge_fee, 0.2 if charge_fee else 0, stop_losing)
    text = " ".join(block.proto.body for block in page.get("html") if "choices" in block.proto.body or "With these" in block.proto.body)
    numbers = [m.short_rupees(abs(t.total[~t.stopped].sum())), *t.margin_per_order.map(m.rupees)]
    good = good and not page.exception and all(x in text for x in numbers) and text.count(">Stopped<") == t.stopped.sum()
    choices += 1
if part != "filters":
    check("Test the decision shows the right numbers", good, f"{choices} mixes of switches tried")

page.selectbox(key="band").set_value(m.BANDS[0])
page.selectbox(key="week").set_value(week_list[2]).run()
check("Night before launch shows a clear message, not an error",
      not page.exception and "No orders match" in page.info[0].value)

print(f"\n{len(failed)} failed" if failed else "\nAll checks passed")
sys.exit(1 if failed else 0)
