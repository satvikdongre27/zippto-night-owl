"""Builds the report and the CFO memo (Markdown and PDF, in docs). Run build.py first, then: python make_report.py

No number is typed by hand. The steps are:
  1. Work out every number and save it in docs/results/numbers.json
  2. Draw the charts into docs/charts
  3. Fill the {blanks} in docs/report_template.md and docs/memo_template.md with those numbers
  4. Turn both into PDFs
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
import duckdb
import markdown
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from pypdf import PdfWriter
from scipy import stats

ROOT = Path(__file__).parent
DOCS, RESULTS, CHARTS = ROOT / "docs", ROOT / "docs" / "results", ROOT / "docs" / "charts"
sys.path.insert(0, str(ROOT / "app"))
import metrics as m
from metrics import commas, rupees

NIGHT, DAY, GREY = "#cc6f14", "#5b6fe0", "#6b7180"          # amber = night, blue = day (darker than on the dark dashboard)
CITIES = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
LATE_FEE = 9                    # late night handling fee, rupees per order from 2 am to 4 am. A choice in the decision, not a result.
FEE_CITIES = ["Bengaluru", "Mumbai"]      # the decision charges it only here
REPO = "https://github.com/satvikdongre27/zippto-night-owl/blob/main/docs"


# ---------- Small helpers for writing numbers ----------
def signed(value, digits=1, unit="%"):
    """14.85 becomes +14.9%. A value that rounds to zero gets no sign."""
    text = f"{value:+.{digits}f}"
    return (text if float(text) != 0 else text[1:]) + unit


def signed_rupees(value):
    return ("+" if value > 0 else "") + rupees(value)


def p_value(p):
    return "under 0.001" if p < 0.001 else f"{p:.3f}" if p < 0.1 else f"{p:.2f}"


def about(amount):
    """Estimates are rounded to the nearest thousand, so they do not look more exact than they are."""
    return f"₹{commas(round(amount, -3))}"


def table(headers, rows, text_columns=(0,)):
    """A Markdown table. Text columns are lined up on the left, number columns on the right."""
    lines = [headers, ["---" if i in text_columns else "---:" for i in range(len(headers))], *rows]
    return "\n".join("| " + " | ".join(str(cell) for cell in line) + " |" for line in lines)


# ---------- 1. Numbers ----------
def cleaning_numbers(db):
    """How many rows each cleaning step changed or removed."""
    one = lambda sql: db.sql(sql).fetchall()[0][0]
    raw = one("select count(*) from raw")
    city = one("select count(*) from raw join std using (raw_row) where raw.city <> std.city")
    utc = one("select count(*) from raw where created_at like '%Z'")
    after_duplicates = one("select count(*) from dedup")
    tests = one("select count(*) from dedup where is_test")
    refunds = one("select count(*) from refunds")
    cancelled = one("select count(*) from dedup where not is_test and status = 'CANCELLED'")
    clean = one("select count(*) from orders")
    duplicates = raw - after_duplicates
    exact = raw - one("select count(*) from (select distinct * exclude (raw_row) from raw)")
    spellings = one("select count(distinct city) from raw")

    rows, left = [["Raw file", "", "", commas(raw), "Every row as supplied"]], raw
    for step, changed, removed, fix in [
            ("City spellings", city, 0, f"{spellings} spellings turned into {len(CITIES)} city names"),
            ("UTC times", utc, 0, "Old POS rows were in UTC. Added 5 h 30 min to get India time"),
            ("Duplicates", 0, duplicates, "Kept one row for each order"),
            ("Test orders", 0, tests, "Removed rows marked as tests"),
            ("Refund rows", 0, refunds, "Moved to their own table and linked to the original order"),
            ("Cancelled orders", 0, cancelled, "Kept delivered orders only")]:
        before, left = left, left - removed
        rows.append([step, commas(before), f"{commas(changed)} changed" if changed else f"{commas(removed)} removed",
                     commas(left), fix])
    assert left == clean, "The cleaning steps do not add up"
    day = lambda sql: f"{one(sql).day} {one(sql):%B %Y}"
    return {
        "first_day": day("select min(order_date) from orders"), "last_day": day("select max(order_date) from orders"),
        "launch_day": day("select min(order_date) from orders where since_launch"),
        "raw_rows": commas(raw), "clean_orders": commas(clean), "duplicates": commas(duplicates),
        "exact_copies": commas(exact), "hidden_copies": commas(duplicates - exact), "utc_rows": commas(utc),
        "utc_wrong": commas(one("""select count(*) from orders where source_system = 'legacy_pos'
                                   and (hour(placed_ist - interval 330 minute) < 4) <> is_night""")),
        "refund_rows": commas(refunds),
        "refunds_wrong": commas(one("""select count(*) from refunds join orders using (order_id)
                                       where (hour(refund_time) < 4) <> is_night""")),
        "cleaning_table": table(["Step", "Rows before", "Rows affected", "Rows after", "What was done"], rows, text_columns=(0, 4)),
    }


def margin_numbers(db):
    """Margin per order: the step-by-step ladder, then by city, then by hour."""
    orders, cost, _ = m.load()
    weeks = sorted(cost.week.unique())
    orders, cost = m.pick(orders, weeks=weeks), m.pick(cost, weeks=weeks)
    time = m.summarise(orders, cost, ["time"])
    night, day = time.loc["Night"], time.loc["Day"]

    parts = db.sql("""select is_night, avg(gmv) gmv, avg(discount) discount, avg(net_revenue) revenue, avg(rider_cost) rider,
                             avg(packaging_cost) packaging, avg(margin_before_store) before_store, avg(refund_amount) refund
                      from order_margin where since_launch group by is_night""").df().set_index("is_night")
    n, d = parts.loc[True], parts.loc[False]
    share, store_cost_each = db.sql("select gross_margin_on_goods, night_store_cost_per_store_per_night_inr from cost").fetchall()[0]
    line = lambda name, a, b: [name, rupees(a), rupees(b)]
    ladder = [
        line("GMV (value of the goods)", n.gmv, d.gmv),
        line("Discount", -n.discount, -d.discount),
        line(f"**Net revenue**: {share:.0%} of (GMV - discount) + delivery fee", n.revenue, d.revenue),
        line("Rider", -n.rider, -d.rider),
        line("Packaging", -n.packaging, -d.packaging),
        line("**Margin before store cost**", n.before_store, d.before_store),
        line("Night store cost", -night.store_cost / night.orders, 0),
        ["**Final margin per order**", f"**{rupees(night.margin_per_order)}**", f"**{rupees(day.margin_per_order)}**"],
        line(f"If we also lose our {share:.0%} share of refunds", night.margin_per_order - share * n.refund, day.margin_per_order - share * d.refund),
        line("If we lose the full refund", night.margin_per_order - n.refund, day.margin_per_order - d.refund)]

    night_orders, store_nights = orders[orders.is_night], db.sql("select city, count(*) n from store_nights group by city").df().set_index("city").n
    city = m.summarise(night_orders, cost, ["city"]).loc[CITIES]
    city["per_store"] = city.orders / store_nights
    city["needed"] = store_cost_each / (city.margin_before_store / city.orders)          # orders that pay for one store-night
    hour = m.summarise(night_orders, cost, ["order_hour"])
    band_city = m.summarise(orders, cost, ["band", "city"]).margin_per_order.unstack("city")[CITIES]
    band_city["All cities"] = m.summarise(orders, cost, ["band"]).margin_per_order
    hour_name = lambda h: f"{12 if h == 0 else h} am to {h + 1} am"
    lowest, highest = db.sql("select min(night_orders), max(night_orders) from store_nights").fetchall()[0]

    quick = orders[~orders.is_night].promised_minutes.max()        # the day promise, used to compare both on the same clock
    numbers = {
        "night_margin": rupees(night.margin_per_order), "day_margin": rupees(day.margin_per_order),
        "night_loss": rupees(-night.margin_per_order), "night_total_loss": f"₹{commas(-night.margin)}",
        "night_before_store": rupees(n.before_store), "store_cost_each": f"₹{commas(store_cost_each)}",
        "store_cost_total": f"₹{commas(night.store_cost)}", "store_cost_per_order": rupees(night.store_cost / night.orders),
        "night_stores": len(cost.store_id.unique()), "nights": len(cost.order_date.unique()), "weeks_live": len(weeks),
        "break_even": f"{store_cost_each / n.before_store:.1f}", "per_store": f"{night.orders / store_nights.sum():.1f}",
        "fewest_orders": lowest, "most_orders": highest, "rider_night": rupees(n.rider), "rider_day": rupees(d.rider),
        "best_city": city.margin_per_order.idxmax(), "best_city_loss": rupees(-city.margin_per_order.max()),
        "best_hour_margin": signed_rupees(hour.margin_per_order.max()), "worst_hour_loss": rupees(-hour.margin_per_order.min()),
        "night_refund_margin": rupees(night.margin_per_order - share * n.refund),
        "night_full_refund_margin": rupees(night.margin_per_order - n.refund),
        "night_within_10": f"{100 * (night_orders.delivered_minutes <= quick).mean():.1f}%",
        "day_within_10": f"{100 * (orders[~orders.is_night].delivered_minutes <= quick).mean():.1f}%",
        "night_promise": night_orders.promised_minutes.max(), "day_promise": quick,
        "band_table": table(["Hour band", *band_city.columns],
                            [[band, *map(signed_rupees, band_city.loc[band])] for band in m.BANDS]),
        "weak_cities_share": f"{100 * city.margin[['Gurugram', 'Hyderabad']].sum() / city.margin.sum():.0f}%",
        "ladder_table": table(["Per order, since launch", "Night", "Day"], ladder),
        "city_table": table(
            ["City", "Night orders", "Orders per store per night", "Orders needed to break even", "Margin per night order", "Total over the period"],
            [[name, commas(r.orders), f"{r.per_store:.1f}", f"{r.needed:.1f}", rupees(r.margin_per_order), f"{'-' if r.margin < 0 else ''}₹{commas(abs(r.margin))}"]
             for name, r in city.iterrows()]),
        "hour_table": table(
            ["Hour", "Night orders", "Margin before store cost", "Store cost per order", "Final margin per order"],
            [[hour_name(h), commas(r.orders), rupees(r.margin_before_store / r.orders), rupees(-r.store_cost / r.orders), signed_rupees(r.margin_per_order)]
             for h, r in hour.iterrows()]),
    }
    for name, r in city.iterrows():
        numbers[f"{name.lower()}_loss"] = rupees(-r.margin_per_order)
    return numbers, city, hour


def answer_numbers(db):
    """Runs the 12 saved queries again and writes each answer in words."""
    q = {f.stem: db.sql(f.read_text()).df() for f in sorted((ROOT / "sql" / "questions").glob("q*.sql"))}
    both = lambda name, column, write: [write(x) for x in q[name].sort_values("is_night", ascending=False)[column]]
    percent = lambda x: f"{x:.2f}%"
    aov, on_time, margin, refund = (both("q04", "aov", rupees), both("q05", "on_time_pct", percent),
                                    both("q06", "margin_per_order", rupees), both("q09", "refund_rate_pct", percent))
    cities = "<br>".join(f"{r.city_rank}. {r.city} ₹{commas(r.net_gmv)}" for r in q["q02"].itertuples())
    worst, repeat, test = q["q07"].iloc[0], q["q08"].iloc[0], q["q12"].iloc[0]
    rows = [
        ("Delivered orders after cleaning", commas(q["q01"].iloc[0, 0])),
        ("Net GMV by city since launch, ranked", cities),
        ("Night share of orders since launch", percent(q["q03"].iloc[0, 0])),
        ("Average order value", f"Night {aov[0]}, day {aov[1]}"),
        ("Delivered within the promised time", f"Night {on_time[0]}, day {on_time[1]} (different promises, see section 3)"),
        ("Contribution margin per order", f"Night {margin[0]}, day {margin[1]}"),
        ("City with the most negative night margin", f"{worst.city}, {rupees(worst.margin_per_night_order)} per night order"),
        ("Night repeat rate", f"{percent(repeat.repeat_rate_pct)} ({commas(repeat.repeat_customers)} of {commas(repeat.night_customers)} night customers)"),
        ("Refund rate", f"Night {refund[0]}, day {refund[1]}"),
        ("Duplicate order rows removed", commas(q["q10"].iloc[0, 0])),
        ("Raw rows stamped in UTC", commas(q["q11"].iloc[0, 0])),
        ("Night orders per assigned user", f"Free delivery {test.free_per_user:.4f}, control {test.control_per_user:.4f}, lift {signed(test.lift_pct, 2)}")]
    return {
        "answers_table": table(["No.", "Question", "Answer"], [[i, *row] for i, row in enumerate(rows, 1)], text_columns=(0, 1, 2)),
        "night_on_time": on_time[0], "day_on_time": on_time[1], "night_share": percent(q["q03"].iloc[0, 0]),
        "assigned_users": commas(test.free_users + test.control_users),
        "free_users": commas(test.free_users), "control_users": commas(test.control_users),
    }


def read_experiment():
    """Runs notebooks/experiment.py, saves what it prints, and reads the numbers back from that saved file."""
    text = subprocess.run([sys.executable, ROOT / "notebooks" / "experiment.py"], capture_output=True, text=True, check=True).stdout
    (RESULTS / "experiment.txt").write_text(text)
    number = r"([+-]?[\d.]+)"
    pattern = (rf"^(.+?)\s+free\s+{number}\s+control\s+{number}\s+diff {number} \[{number}, {number}\]"
               rf"(?:\s+lift {number}% \[{number}, {number}\]\s+p=(\S+))?")
    columns = ["free", "control", "diff", "low", "high", "lift", "lift_low", "lift_high", "p"]
    rows = {found[0]: [float(x) if x else np.nan for x in found[1:]] for found in re.findall(pattern, text, re.M)}
    results = pd.DataFrame(rows, index=columns).T
    exact = results.index != "night AOV"                    # printed with 4 decimals, so subtracting avoids rounding twice
    results.loc[exact, "diff"] = results.free - results.control
    return results, text


def balance_numbers(db):
    """Was the split fair? Compares things that happened BEFORE the experiment, so the groups should look alike."""
    one = lambda sql: db.sql(sql).fetchall()[0][0]
    users = db.sql("""select e.customer_id, e.experiment_group = 'free_delivery' as free, c.city,
                             datediff('day', c.signup_date::date, date '2026-09-28') as signup_age,
                             count(o.order_id) filter (o.since_launch and o.is_night) as night_orders,
                             count(o.order_id) filter (not o.since_launch) as orders_before
                      from experiment e join customers c using (customer_id) left join orders o using (customer_id)
                      group by all""").df()
    users["free"] = users.free.astype(int)
    free, control = users[users.free == 1], users[users.free == 0]
    signup = stats.ttest_ind(free.signup_age, control.signup_age, equal_var=False)
    # Does the answer change if we allow for sign-up date, city and earlier orders?
    model = smf.ols("night_orders ~ free + signup_age + orders_before + C(city)", users).fit(cov_type="HC1")
    base = control.night_orders.mean()
    low, high = model.conf_int().loc["free"]
    return {
        "in_both_groups": one("select count(*) from (select customer_id from experiment group by 1 having count(distinct experiment_group) > 1)"),
        "assigned_twice": one("select count(*) - count(distinct customer_id) from experiment"),
        "not_in_customers": one("select count(*) from experiment anti join customers using (customer_id)"),
        "assigned_on": f"{one('select min(assigned_at)::date from experiment'):%d %B %Y}",
        "assigned_days": one("select count(distinct assigned_at::date) from experiment"),
        "signup_free": f"{free.signup_age.mean():.1f}", "signup_control": f"{control.signup_age.mean():.1f}",
        "signup_gap": f"{abs(free.signup_age.mean() - control.signup_age.mean()):.1f}", "signup_p": p_value(signup.pvalue),
        "signup_gap_sd": f"{abs(free.signup_age.mean() - control.signup_age.mean()) / users.signup_age.std():.3f}",
        "adjusted_lift": f"{100 * model.params.free / base:.1f}%",
        "adjusted_low": f"{100 * low / base:.1f}%", "adjusted_high": f"{100 * high / base:.1f}%",
    }


def experiment_numbers(db):
    e, text = read_experiment()
    numbers = balance_numbers(db)
    find = lambda pattern: re.search(pattern, text).group(1)
    primary, conversion, frequency = e.loc["night orders per user (primary)"], e.loc["conversion"], e.loc["orders per night customer"]
    before, margin, day = e.loc["orders before launch"], e.loc["night margin per user, pre-store"], e.loc["day orders per user"]
    total, aov = e.loc["day+night margin per user"], e.loc["night AOV"]
    span = lambda low, high, write: f"{write(low)} to {write(high)}"
    points = lambda x: signed(100 * x, 2, " points")
    plain = lambda x: f"{x:.1f}%"                           # no plus sign, for use inside a sentence
    lift = lambda r: [signed(r.lift), span(r.lift_low, r.lift_high, signed), p_value(r.p)]
    clear = lambda r: "Yes" if r.low * r.high > 0 else "No"

    aov_p = 2 * stats.norm.sf(abs(aov["diff"]) / ((aov.high - aov.low) / (2 * 1.96)))       # the script does not print this one

    results = [
        ["**Night orders per user** (main measure)", f"{primary.free:.4f}", f"{primary.control:.4f}", *lift(primary), clear(primary)],
        ["Conversion (ordered at night at all)", f"{conversion.free:.2%}", f"{conversion.control:.2%}", points(conversion["diff"]),
         f"{signed(100 * conversion.low, 2, '')} to {points(conversion.high)}", p_value(conversion.p), clear(conversion)],
        ["Frequency (orders per night customer)*", f"{frequency.free:.2f}", f"{frequency.control:.2f}", *lift(frequency), clear(frequency)],
        ["Average night order value*", rupees(aov.free), rupees(aov.control), signed_rupees(aov["diff"]),
         span(aov.low, aov.high, signed_rupees), p_value(aov_p), clear(aov)],
        ["Day orders per user", f"{day.free:.2f}", f"{day.control:.2f}", *lift(day), clear(day)]]

    # Store cost is the same whatever the group, so share it equally over every assigned user.
    cost_per_user = db.sql("select (select sum(store_cost) from store_nights) / (select count(*) from experiment)").fetchall()[0][0]
    money = lambda name, r, change=0: [name, rupees(r.free - change), rupees(r.control - change), signed_rupees(r["diff"]),
                                       span(r.low, r.high, signed_rupees)]
    margins = [money("Night margin before store cost", margin), money("Night margin after store cost", margin, cost_per_user),
               money("Day + night margin before store cost", total)]

    # How much extra would each user have to order for free delivery to pay for itself?
    earn_free, earn_control = margin.free / primary.free, margin.control / primary.control
    weeks = e[e.index.str.startswith("week ")]
    numbers.update({
        "lift": plain(primary.lift), "lift_low": plain(primary.lift_low), "lift_high": plain(primary.lift_high),
        "groups_p": find(r"group sizes .* p = ([\d.]+)"), "city_p": find(r"city mix p = ([\d.]+)"),
        "before_free": f"{before.free:.2f}", "before_control": f"{before.control:.2f}", "before_p": p_value(before.p),
        "conversion_change": points(conversion["diff"]), "frequency_lift": plain(frequency.lift),
        "margin_drop": rupees(-margin["diff"]), "total_margin_drop": rupees(-total["diff"]), "total_margin_p": p_value(total.p),
        "earn_free": rupees(earn_free), "earn_control": rupees(earn_control), "lift_needed": f"{100 * (earn_control / earn_free - 1):.0f}%",
        "week_1_lift": plain(weeks.lift.iloc[0]), "last_week_lift": signed(weeks.lift.iloc[-1]),
        "last_week_low": signed(weeks.lift_low.iloc[-1]), "last_week_high": signed(weeks.lift_high.iloc[-1]),
        "shrink": f"{find(r'shrinks each week by ([\d.]+)%')}%", "shrink_p": p_value(float(find(r"shrinks each week .* p = (\S+)"))),
        "results_table": table(["Measure", "Free delivery", "Control", "Change", "95% range", "p-value", "Clear effect?"], results),
        "experiment_margin_table": table(["Per assigned user", "Free delivery", "Control", "Change", "95% range"], margins),
        "weeks_table": table(["Week since launch", *range(1, len(weeks) + 1)], [
            ["Lift", *map(signed, weeks.lift)], ["95% range, low end", *map(signed, weeks.lift_low)],
            ["95% range, high end", *map(signed, weeks.lift_high)]]),
    })
    return numbers, weeks


def what_if_numbers(db):
    """If free delivery stopped: assume every user behaves like the control group in their city."""
    users = db.sql("""
        select c.city, e.experiment_group, count(o.order_id) as orders, coalesce(sum(o.margin_before_store), 0) as earned
        from experiment e join customers c using (customer_id)
        left join order_margin o on o.customer_id = e.customer_id and o.is_night and o.since_launch
        group by e.customer_id, c.city, e.experiment_group""").df()
    stores = db.sql("select city, sum(store_cost) as cost, count(*) as store_nights from store_nights group by city").df().set_index("city")
    best_night = db.sql("select city, max(night_orders) as n from store_nights group by city").df().set_index("city").n
    rows, plan = [], {}
    for city in CITIES:
        everyone = users[users.city == city]
        control = everyone[everyone.experiment_group == "control"]
        orders = control.orders.mean() * len(everyone)
        # Share the store cost over every user in the city. Margin per order is then total margin / total orders.
        margin = control.earned - stores.cost[city] / len(everyone)
        per_order = margin.sum() / control.orders.sum()
        error = np.sqrt(len(control)) * (margin - per_order * control.orders).std() / control.orders.sum()
        nightly_cost = stores.cost[city] / stores.store_nights[city]
        plan[city] = {"per_store": orders / stores.store_nights[city], "margin": per_order, "total": per_order * orders,
                      "low": per_order - 1.96 * error, "high": per_order + 1.96 * error,
                      "earned": control.earned.sum() / control.orders.sum(), "nightly_cost": nightly_cost,
                      "best_night": best_night[city]}
        rows.append([city, f"{orders / stores.store_nights[city]:.1f}", signed_rupees(per_order),
                     f"{signed_rupees(per_order - 1.96 * error)} to {signed_rupees(per_order + 1.96 * error)}",
                     f"{'-' if per_order < 0 else '+'}₹{commas(abs(per_order * orders))}"])
    plan = pd.DataFrame(plan).T
    plan["needed"] = plan.nightly_cost / plan.earned                  # orders a store needs each night to cover its cost
    best = plan.margin.idxmax()
    return {"what_if_table": table(["City", "Orders per store per night", "Margin per night order", "95% range", "Total over 8 weeks"], rows),
            "what_if_best_city": best, "what_if_best_margin": rupees(plan.margin[best])}, plan


def offer_numbers(db):
    """Would a smaller offer work? Tests two ideas: free delivery above an amount, and only for new customers."""
    fee, share = db.sql("select max(delivery_fee), any_value(gross_margin_on_goods) from order_margin, cost where is_night").fetchall()[0]
    baskets = db.sql("""select gmv from order_margin join experiment using (customer_id)
                        where is_night and since_launch and experiment_group = 'control'""").df().gmv
    rows = [[f"₹{commas(amount)}", f"{100 * (baskets >= amount).mean():.1f}%", rupees(fee * (baskets >= amount).mean())]
            for amount in (300, 500, 700, 1000)]

    # "New" means no orders in the 8 weeks before launch. The data starts then, so we cannot see older orders.
    users = db.sql("""select e.experiment_group = 'free_delivery' as free, c.city,
                             count(o.order_id) filter (not o.since_launch) = 0 as new,
                             count(o.order_id) filter (o.since_launch and o.is_night) > 0 as ordered
                      from experiment e join customers c using (customer_id) left join orders o using (customer_id)
                      group by e.customer_id, e.experiment_group, c.city""").df()
    users[["free", "new", "ordered"]] = users[["free", "new", "ordered"]].astype(int)
    result, lines = {}, []
    for key, name in [(1, "New: no orders in the 8 weeks before launch"), (0, "Had ordered in those 8 weeks")]:
        model = smf.ols("ordered ~ free", users[users.new == key]).fit(cov_type="HC1")      # difference in shares, with a 95% range
        low, high = 100 * model.conf_int().loc["free"]
        control, change = 100 * model.params.Intercept, 100 * model.params.free
        result[key] = (control, control + change, model.pvalues.free)
        lines.append([name, f"{control + change:.1f}%", f"{control:.1f}%", signed(change, 1, " points"),
                      f"{signed(low, 1, '')} to {signed(high, 1, ' points')}", p_value(model.pvalues.free)])
    gap = smf.ols("ordered ~ free * new", users).fit(cov_type="HC1")                        # is the effect really different for new users?
    control, free, p = result[1]
    offer_users = users[(users.new == 1) & users.city.isin(["Bengaluru", "Mumbai"])]
    return {
        "fee": rupees(fee), "top_up": f"₹{fee / share:.0f}", "threshold_table": table(
            ["Free delivery above", "Night orders already above it", "Fee given up per night order"], rows),
        "new_table": table(["Users", "Free delivery", "Control", "Change", "95% range", "p-value"], lines),
        "new_free": f"{free:.1f}%", "new_control": f"{control:.1f}%", "new_p": p_value(p), "new_gap_p": p_value(gap.pvalues["free:new"]),
        "offer_cost": about(fee * len(offer_users) * free / 100),
    }


def late_fee_numbers(db, plan):
    """What the new late night fee would bring in if nobody stops ordering, and how many lost orders would cancel it out."""
    control = db.sql("""select c.city, o.order_hour in (2, 3) as late, o.margin_before_store as earned
                        from order_margin o join experiment e using (customer_id) join customers c using (customer_id)
                        where o.is_night and o.since_launch and e.experiment_group = 'control'""").df()
    plan["fee_per_order"] = LATE_FEE * control.groupby("city").late.mean()                  # spread over all night orders
    plan["orders"] = plan.total / plan.margin
    plan["fee_total"] = plan.fee_per_order * plan.orders
    plan["needed_with_fee"] = plan.nightly_cost / (plan.earned + plan.fee_per_order)
    late_order_earns = control[control.late].earned.mean()
    rows = [[city, commas(row.fee_total / LATE_FEE), f"₹{commas(row.fee_total)}", signed_rupees(row.margin),
             signed_rupees(row.margin + row.fee_per_order), f"{row.needed_with_fee:.1f}"] for city, row in plan.loc[CITIES].iterrows()]
    return {
        "late_fee": f"₹{LATE_FEE}", "late_fee_kept_total": about(plan.fee_total[FEE_CITIES].sum()),
        "late_fee_limit": f"{100 * LATE_FEE / (late_order_earns + LATE_FEE):.0f}%",
        "mumbai_with_fee": rupees(plan.margin["Mumbai"] + plan.fee_per_order["Mumbai"]),
        "late_fee_table": table(["City", "Orders from 2 am to 4 am", "Fee collected", "Margin per night order without the fee",
                                 "With the fee", "Orders needed with the fee"], rows),
    }


def decision_numbers(plan, weeks_measured, trial_weeks=2):
    """What the chosen decision needs and costs. `plan` is each city without free delivery for everyone."""
    weak, kept = plan.loc[["Gurugram", "Hyderabad"]], plan.loc[["Bengaluru", "Mumbai"]]
    trial_cost = -weak.total.sum() * trial_weeks / weeks_measured
    growth = 100 * (weak.needed / weak.per_store - 1)
    needed = plan.needed_with_fee.where(plan.index.isin(FEE_CITIES), plan.needed)          # the fee only helps where it is charged
    pass_mark = np.ceil(needed).astype(int)
    assert (weak.best_night < weak.needed).all(), "The memo says no store ever reached its pass mark. That is no longer true."
    return {
        "trial_weeks": trial_weeks, "trial_cost": about(trial_cost), "kept_total": about(kept.total.sum()),
        "first_8_weeks_loss": about(trial_cost - kept.total.sum()),
        "pass_mumbai": pass_mark["Mumbai"], "pass_gurugram": pass_mark["Gurugram"], "pass_hyderabad": pass_mark["Hyderabad"],
        "weak_per_store": f"{weak.per_store.mean():.0f}", "growth_needed": f"{growth.min():.0f}% to {growth.max():.0f}%",
        "mumbai_loss_after": rupees(-plan.margin["Mumbai"]),
        "mumbai_low": signed_rupees(plan.low["Mumbai"]), "mumbai_high": signed_rupees(plan.high["Mumbai"]),
    }


def bonus_numbers(db):
    """The forecast (made by notebooks/forecast.py), and whether night users order more in the day."""
    subprocess.run([sys.executable, ROOT / "notebooks" / "forecast.py"], capture_output=True, check=True)
    forecast, test = pd.read_csv(RESULTS / "forecast.csv"), pd.read_csv(RESULTS / "forecast_test.csv", index_col="name").value
    value = lambda name: float(test[name])
    stores = db.sql("select count(*) from stores where night_enabled").fetchall()[0][0]
    day_orders = db.sql("""
        with counts as (select e.customer_id, count(o.order_id) filter (o.since_launch and o.is_night) > 0 as night_user,
                               count(o.order_id) filter (o.since_launch and not o.is_night) as after,
                               count(o.order_id) filter (not o.since_launch and not o.is_night) as before
                        from experiment e left join orders o using (customer_id) group by e.customer_id)
        select night_user, avg(before) as before, avg(after) as after from counts group by 1""").df().set_index("night_user")
    first = forecast.iloc[0]
    numbers = {
        "forecast_night": f"{first.forecast:.0f}", "forecast_low": f"{first.low:.0f}", "forecast_high": f"{first.high:.0f}",
        "forecast_total": commas(value("total_forecast")), "forecast_total_low": commas(value("total_low")),
        "forecast_total_high": commas(value("total_high")), "forecast_window": test["window_nights"],
        "forecast_from": f"{pd.Timestamp(forecast.night.iloc[0]):%d %B %Y}", "forecast_to": f"{pd.Timestamp(forecast.night.iloc[-1]):%d %B %Y}",
        "forecast_per_store": f"{first.forecast / stores:.1f}", "forecast_winner": test["winner"],
        "miss_average": f"{value('miss_average'):.1f}", "miss_last_week": f"{value('miss_last_week'):.1f}",
        "nights_inside": test["nights_inside_range"], "weekday_p": p_value(value("weekday_p")),
        "forecast_test_table": table(["Test on the 2 hidden weeks", "Average miss per night", "Total for 14 nights"], [
            [f"Average of the last {test['window_nights']} nights", f"{value('miss_average'):.1f}", commas(value("total_average"))],
            ["Same as last week", f"{value('miss_last_week'):.1f}", commas(value("total_last_week"))],
            ["What really happened", "", commas(value("total_actual"))]]),
        "day_orders_table": table(["Day orders per user", "8 weeks before launch", "8 weeks after launch"], [
            [name, f"{day_orders.before[key]:.2f}", f"{day_orders.after[key]:.2f}"]
            for name, key in [("Ordered at night at least once", True), ("Never ordered at night", False)]]),
    }
    return numbers, forecast


# ---------- 2. Charts ----------
def save(fig, name):
    fig.savefig(CHARTS / name, dpi=200, bbox_inches="tight", facecolor="white")
    plt.close(fig)


def draw_margin(city, hour):
    """Night margin per order: by city on the left, by hour on the right."""
    fig, axes = plt.subplots(1, 2, figsize=(9, 3.2))
    names = {0: "12 am", 1: "1 am", 2: "2 am", 3: "3 am"}
    for ax, table_, labels, title in [(axes[0], city, list(city.index), "By city"),
                                      (axes[1], hour, [names[h] for h in hour.index], "By hour the order was placed")]:
        bars = ax.bar(labels, table_.margin_per_order, color=NIGHT, width=0.6)
        ax.bar_label(bars, [signed_rupees(x) for x in table_.margin_per_order], padding=4, fontsize=9.5)
        ax.axhline(0, color="#1d2230", lw=1)
        ax.set_title(title, loc="left", fontsize=11)
        ax.set_yticks([])
        ax.margins(y=0.16)
        ax.spines[["top", "right", "left", "bottom"]].set_visible(False)
        ax.tick_params(axis="x", length=0, pad=6)
    save(fig, "margin_night.png")


def draw_lift(weeks):
    """Extra night orders from free delivery, week by week, with the 95% range."""
    x = range(1, len(weeks) + 1)
    fig, ax = plt.subplots(figsize=(9, 3))
    ax.fill_between(x, weeks.lift_low, weeks.lift_high, color=NIGHT, alpha=0.18, lw=0, label="95% range")
    ax.plot(x, weeks.lift, color=NIGHT, lw=2, marker="o", ms=6, label="Lift")
    for i, value in zip(x, weeks.lift):
        ax.annotate(signed(value), (i, value), textcoords="offset points", xytext=(0, 9), ha="center", fontsize=9.5)
    ax.axhline(0, color="#1d2230", lw=1)
    ax.set(xlabel="Week since launch", ylabel="Extra night orders, %", xticks=list(x))
    ax.spines[["top", "right", "bottom"]].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="upper right")
    save(fig, "weekly_lift.png")


def draw_forecast(forecast):
    """Night orders so far, then the forecast with its likely range."""
    nights = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True).sql(
        "select order_date as night, count(*) as orders from orders where is_night group by 1 order by 1").df()
    ahead = pd.to_datetime(forecast.night)
    fig, ax = plt.subplots(figsize=(9, 3))
    ax.plot(pd.to_datetime(nights.night), nights.orders, color=NIGHT, lw=1.8, label="Real night orders")
    ax.fill_between(ahead, forecast.low, forecast.high, color=GREY, alpha=0.2, lw=0, label="Likely range for one night (95%)")
    ax.plot(ahead, forecast.forecast, color=GREY, lw=2, ls="--", label="Forecast")
    ax.set(ylabel="Night orders", ylim=(0, nights.orders.max() * 1.3))
    ax.xaxis.set_major_locator(matplotlib.dates.WeekdayLocator(byweekday=0, interval=2))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    ax.spines[["top", "right"]].set_visible(False)
    ax.legend(frameon=False, fontsize=9, loc="lower left", ncols=3)
    save(fig, "forecast.png")


# ---------- 3 and 4. Fill the report and make the PDF ----------
def fill(template, numbers):
    """Puts the numbers into the {blanks}. Python stops with an error if a blank has no number."""
    real_minus = {name: re.sub(r"-(?=[₹\d])", "\u2212", value) for name, value in numbers.items()}     # a hyphen can split from its number
    return template.read_text().format_map(real_minus)


def find_browser():
    for name in ["google-chrome", "chromium", "chromium-browser", "chrome", "msedge", "/opt/pw-browsers/chromium",
                 "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
                 r"C:\Program Files\Google\Chrome\Application\chrome.exe"]:
        if shutil.which(name):
            return shutil.which(name)
    sys.exit("Install Google Chrome to make the PDF. The Markdown report is ready.")


def make_pdf(source, style="report.css"):
    """Markdown -> web page -> PDF, using Chrome's own Print to PDF."""
    body = markdown.markdown(source.read_text(), extensions=["tables", "sane_lists"])
    body = body.replace("\u2212₹", "\u2212&#8288;₹")          # keeps the minus sign and the rupee sign on the same line
    body = re.sub(r'href="(\w+)\.md"', rf'href="{REPO}/\1.pdf"', body)      # links in a PDF must be full web addresses
    page = source.with_suffix(".html")
    page.write_text(f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{source.read_text().splitlines()[0].lstrip("# ")}</title>'
                    f'<link rel="stylesheet" href="{style}"><body class="{source.stem}">{body}</body></html>')
    subprocess.run([find_browser(), "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                    "--virtual-time-budget=8000", f"--print-to-pdf={source.with_suffix('.pdf')}", page.as_uri()],
                   check=True, capture_output=True)
    page.unlink()


def join_pdfs(target, **parts):
    """One PDF with the memo first and the report after it, for people who can open only one link."""
    writer = PdfWriter()
    for title, name in parts.items():
        writer.append(DOCS / f"{name}.pdf", outline_item=title.replace("_", " "))
    writer.write(DOCS / target)


def all_numbers():
    db = duckdb.connect(str(ROOT / "zippto.duckdb"), read_only=True)
    margin, city, hour = margin_numbers(db)
    experiment, weeks = experiment_numbers(db)
    bonus, forecast = bonus_numbers(db)
    what_if, plan = what_if_numbers(db)
    numbers = {**cleaning_numbers(db), **margin, **answer_numbers(db), **experiment, **what_if, **offer_numbers(db),
               **late_fee_numbers(db, plan), **decision_numbers(plan, margin["weeks_live"]), **bonus}
    return {name: str(value) for name, value in numbers.items()}, city, hour, weeks, forecast


if __name__ == "__main__":
    plt.rcParams["font.family"] = [f for f in ["Inter", "Arial", "DejaVu Sans"] if f in matplotlib.font_manager.get_font_names()]
    RESULTS.mkdir(exist_ok=True)
    numbers, city, hour, weeks, forecast = all_numbers()
    (RESULTS / "numbers.json").write_text(json.dumps(numbers, indent=1, ensure_ascii=False))
    draw_margin(city, hour)
    draw_lift(weeks)
    draw_forecast(forecast)
    for name, template in [("report", "report_template.md"), ("cfo_memo", "memo_template.md")]:
        (DOCS / f"{name}.md").write_text(fill(DOCS / template, numbers))
        make_pdf(DOCS / f"{name}.md")
        print(f"Made docs/{name}.md and docs/{name}.pdf")
    join_pdfs("memo_and_report.pdf", CFO_memo="cfo_memo", Full_report="report")
    print("Made docs/memo_and_report.pdf")
