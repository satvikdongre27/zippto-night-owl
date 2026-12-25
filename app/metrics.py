"""All the maths behind the dashboard. No page layout in this file.

The page (streamlit_app.py) and the tests (tests/checks.py) both use these
functions, so the page can never show a number the tests did not check.
"""
from pathlib import Path
import numpy as np
import pandas as pd

CLEAN = Path(__file__).parents[1] / "data" / "clean"
NIGHT_HOURS = [0, 1, 2, 3]
LATE_HOURS = [2, 3]                                   # 2 am to 4 am
LATE_FEE = 9                                          # late night handling fee in rupees. A choice in the decision, not a result.
FEE_CITIES = ["Bengaluru", "Mumbai"]                  # the decision charges it only here
BANDS = ["12 am to 4 am (night)", "4 am to 8 am", "8 am to 12 pm",
         "12 pm to 4 pm", "4 pm to 8 pm", "8 pm to 12 am"]


def load():
    """Read the three clean files and add the week, hour band and night/day labels."""
    orders = pd.read_parquet(CLEAN / "orders.parquet", columns=[
        "order_id", "customer_id", "store_id", "city", "placed_ist", "order_date", "order_hour",
        "is_night", "since_launch", "on_time", "gmv", "refund_amount", "margin_before_store",
        "promised_minutes", "delivered_minutes", "experiment_group"])
    nights = pd.read_parquet(CLEAN / "store_nights.parquet")
    users = pd.read_parquet(CLEAN / "users.parquet")

    # Store cost: one row per store, per night, per hour, with the cost split evenly over 4 hours.
    # Nights with no orders are still in this table, so their cost is never lost.
    cost = nights.merge(pd.DataFrame({"order_hour": NIGHT_HOURS}), how="cross")
    cost["store_cost"] = cost.store_cost / len(NIGHT_HOURS)
    cost = cost.rename(columns={"night_date": "order_date"})

    # We only count customers, never show them, so a plain number per customer is enough (and faster).
    orders["customer_id"] = pd.factorize(orders.customer_id)[0]

    first_day = pd.to_datetime(orders.order_date).min()
    for table in (orders, cost):
        table["week"] = (pd.to_datetime(table.order_date) - first_day).dt.days // 7 + 1
        table["band"] = (table.order_hour // 4).map(dict(enumerate(BANDS)))
        table["time"] = np.where(table.order_hour < 4, "Night", "Day")
        table["all"] = "All"
        for column in table.select_dtypes("str").columns.drop("order_id", errors="ignore"):
            table[column] = table[column].astype("category")         # same values, much faster to group
    return orders, cost, users


def pick(table, city=None, band=None, weeks=None, group=None):
    """Keep only the rows that match the filters. None means no filter."""
    if city:
        table = table[table.city == city]
    if band:
        table = table[table.band == band]
    if weeks:
        table = table[table.week.isin(weeks)]
    if group:
        table = table[table.experiment_group == group]
    return table


def summarise(orders, cost, by):
    """One row per group (for example by=["city"]), with every number the page shows."""
    g = orders.groupby(by)
    t = pd.DataFrame({
        "orders": g.size(),
        "gmv": g.gmv.sum(),
        "refunds": g.refund_amount.sum(),
        "on_time": 100 * g.on_time.mean(),
        "margin_before_store": g.margin_before_store.sum(),
    })
    # Repeat rate: of the customers who ordered, how many ordered 2 or more times.
    orders_per_customer = orders.groupby(by + ["customer_id"]).size()
    t["repeat_rate"] = 100 * (orders_per_customer >= 2).groupby(by).mean()

    # "outer" keeps a store or hour that had cost but no orders.
    t = t.join(cost.groupby(by).store_cost.sum(), how="outer")
    t[["orders", "store_cost"]] = t[["orders", "store_cost"]].fillna(0)
    t["net_gmv"] = t.gmv - t.refunds
    t["aov"] = t.gmv / t.orders
    t["margin"] = t.margin_before_store.fillna(0) - t.store_cost
    t["margin_per_order"] = t.margin / t.orders.where(t.orders > 0)
    return t


def weekly_lift(orders, users, city=None):
    """Extra night orders from free delivery, in %, for each week since launch.

    We divide by ALL assigned users, including those who never ordered at night.
    The 95% range uses the same formula as notebooks/experiment.py.
    """
    night = pick(orders[orders.is_night], city=city)
    if city:
        users = users[users.city == city]
    size = users.experiment_group.value_counts()

    per_user = night.groupby(["week", "experiment_group", "customer_id"]).size()
    total = per_user.groupby(["week", "experiment_group"]).sum().unstack()
    squares = (per_user ** 2).groupby(["week", "experiment_group"]).sum().unstack()

    mean = total / size
    error = (squares / size - mean ** 2) / (size - 1)      # squared standard error of each mean
    free, control = mean.free_delivery, mean.control
    ratio = free / control
    ratio_error = np.sqrt(error.free_delivery / control ** 2 + free ** 2 * error.control / control ** 4)
    return pd.DataFrame({
        "free": free, "control": control,
        "lift": 100 * (ratio - 1),
        "low": 100 * (ratio - 1 - 1.96 * ratio_error),
        "high": 100 * (ratio - 1 + 1.96 * ratio_error),
    })


def try_decision(orders, cost, users, end_free=False, charge_fee=False, lost=0, stop_losing=False):
    """What each city's nights would earn since launch if Zippto made these changes. An estimate, not a test.

    end_free     every user orders like the control group in their city
    charge_fee   add the late night handling fee in FEE_CITIES
    lost         share of late orders that disappear because of the fee, from 0 to 1
    stop_losing  close nights in a city that would still lose money
    """
    night, scale_up = orders[orders.is_night], 1
    if end_free:
        night = night[night.experiment_group == "control"]
        group = users.groupby(["city", "experiment_group"]).size().unstack()
        scale_up = group.sum(axis=1) / group.control                  # from the control users to every user in the city

    pays_fee = night.order_hour.isin(LATE_HOURS) & night.city.isin(FEE_CITIES) & charge_fee
    stays = 1 - lost * pays_fee                                       # 1 = the order still happens
    earned = stays * (night.margin_before_store + LATE_FEE * pays_fee)

    city = night.city.astype(str)
    t = pd.DataFrame({"orders": stays.groupby(city).sum() * scale_up, "earned": earned.groupby(city).sum() * scale_up})
    nights = cost.groupby(cost.city.astype(str)).store_cost.agg(["sum", "size"])
    store_nights = nights["size"] / len(NIGHT_HOURS)
    t["total"] = t.earned - nights["sum"]
    t["margin_per_order"] = t.total / t.orders
    t["per_store"] = t.orders / store_nights                          # orders per store per night
    t["needed"] = nights["sum"] / store_nights / (t.earned / t.orders)      # store cost of a night / earned per order
    t["stopped"] = stop_losing & (t.total < 0)
    return t


def commas(number):
    """Indian commas: 1234567 becomes 12,34,567."""
    digits = f"{abs(number):.0f}"
    head, tail = digits[:-3], digits[-3:]
    while head:
        head, tail = head[:-2], head[-2:] + "," + tail
    return ("-" if number < 0 else "") + tail


def rupees(number):
    """-21.518 becomes -₹21.52"""
    return f"{'-' if number < 0 else ''}₹{abs(number):.2f}"


def short_rupees(number):
    """13940278 becomes ₹1.39 crore, and 940278 becomes ₹9.40 lakh"""
    if abs(number) >= 1e7:
        return f"₹{number / 1e7:.2f} crore"
    return f"₹{number / 1e5:.2f} lakh"
