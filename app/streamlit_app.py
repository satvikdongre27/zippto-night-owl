"""Zippto Night Owl dashboard. Run: streamlit run app/streamlit_app.py

This file only does the page layout. All the maths is in metrics.py.
"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
import metrics as m

COLOURS = {"Night": "#d78541", "Day": "#798ae4"}      # apricot = night, periwinkle = day, on every chart
INK, MUTED, RULE, PANEL = "#f4f1ed", "#999fa9", "#2a2e36", "#151820"

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
st.html(Path(__file__).parent / "style.css")


@st.cache_resource(show_spinner="Loading orders")      # read the files once, then share them
def load():
    return m.load()


orders, cost, users = load()


# ---------- 1. Small helpers ----------
def day_label(date):
    return f"{date.day} {date:%b}"                    # 28 Sep


def hour_label(hour):
    return f"{hour % 12 or 12} {'am' if hour < 12 else 'pm'}"      # 0 becomes 12 am


def show(fig, height=320):
    """Give every chart the same plain look, then draw it."""
    fig.update_layout(
        height=height, margin=dict(l=4, r=8, t=8, b=4), bargap=0.35,
        paper_bgcolor=PANEL, plot_bgcolor=PANEL,
        font=dict(family="Wix Madefor Text, sans-serif", size=13, color=MUTED),
        legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0, title=None),
        hoverlabel=dict(bgcolor="#0e1017", bordercolor=RULE, font=dict(color=INK)))
    fig.update_xaxes(gridcolor=RULE, zerolinecolor=MUTED, automargin=True, title_font_size=13)
    fig.update_yaxes(gridcolor=RULE, zerolinecolor=MUTED, automargin=True, title_font_size=13)
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False})


def margin_bars(table, name):
    """Night and day margin per order, one pair of bars for each city or store."""
    t = table.reset_index()
    t["label"] = t.margin_per_order.map(m.rupees)
    fig = px.bar(t, y=name, x="margin_per_order", color="time", text="label", barmode="group",
                 color_discrete_map=COLOURS, hover_data={"label": False, "orders": ":,.0f"},
                 category_orders={name: sorted(t[name].unique()), "time": ["Day", "Night"]},
                 labels={"margin_per_order": MARGIN, name: "", "time": "", "orders": "Orders"})
    fig.update_traces(textposition="outside", textfont_color=INK, cliponaxis=False)
    low, high = min(0, t.margin_per_order.min()), max(0, t.margin_per_order.max())
    space = 0.3 * (high - low)                        # room for the labels at both ends
    fig.update_xaxes(range=[low - space, high + space], title="Rupees per order")
    fig.update_yaxes(showgrid=False)
    fig.update_layout(legend_traceorder="reversed")
    show(fig, height=100 + 56 * t[name].nunique())


def hour_bars(table, height=324):
    """Margin per order for each hour. Only the night hours carry a number, in whole rupees."""
    t = table.reset_index()
    t["hour"] = t.order_hour.map(hour_label)
    t["label"] = t.margin_per_order.map("{:.0f}".format).where(t.time == "Night", "")
    fig = px.bar(t, x="hour", y="margin_per_order", color="time", text="label",
                 color_discrete_map=COLOURS, hover_data={"label": False, "orders": ":,.0f"},
                 category_orders={"hour": [hour_label(h) for h in range(24)], "time": ["Night", "Day"]},
                 labels={"margin_per_order": MARGIN, "hour": "Hour the order was placed",
                         "time": "", "orders": "Orders"})
    fig.update_traces(textposition="outside", textfont_color=INK, cliponaxis=False, constraintext="none")
    fig.update_xaxes(showgrid=False, dtick=6, tickangle=0)            # write every sixth hour
    fig.update_yaxes(title="Rupees per order")
    show(fig, height)


week_start = pd.to_datetime(orders.order_date).groupby(orders.week).min()
week_name = {w: f"{day_label(d)} to {day_label(d + pd.Timedelta(days=6))}" for w, d in week_start.items()}
night_weeks = sorted(cost.week.unique())              # the weeks since night delivery launched
launch = day_label(week_start[night_weeks[0]])
last_day = pd.to_datetime(orders.order_date).max()
cost_per_night = 4 * cost.store_cost.max()            # the cost table is per hour, a night is 4 hours


# ---------- 2. Title and the answer so far (the filters do not change this part) ----------
def verdict(time, value):
    """For example: Each night order loses ₹21.52."""
    return f"Each {time.lower()} order {'loses' if value < 0 else 'makes'} {m.rupees(abs(value))}"


launch_orders = m.pick(orders, weeks=night_weeks)
night_orders = launch_orders[launch_orders.is_night]
margin = m.summarise(launch_orders, cost, ["time"]).margin_per_order
night_city = m.summarise(night_orders, cost, ["city"]).sort_values("margin_per_order", ascending=False)
night_hour = m.summarise(night_orders, cost, ["order_hour"]).margin_per_order
worst = night_hour.idxmin()

city_rows = ""
for name, row in night_city.iterrows():
    whole, paise = m.rupees(row.margin_per_order).split(".")
    state = "Loses" if row.margin_per_order < 0 else "Makes"
    city_rows += (f"<li><span class='mark'>{name[0]}</span>"
                  f"<span class='name'>{name}<small>{m.commas(row.orders)} night orders</small></span>"
                  f"<span class='state {state.lower()}'>{state}</span>"
                  f"<span class='amount'>{whole}<i>.{paise}</i></span></li>")

st.html(f"""
<section class="hero">
  <div class="mast"><strong>Zippto Night Owl</strong><span>{launch} to {day_label(last_day)} {last_day.year}</span></div>
  <div class="hero-grid">
    <div class="head">
      <h1>Is night delivery making money?</h1>
      <p>{verdict("Night", margin.Night)}. {verdict("Day", margin.Day)}, after rider, packaging and night store cost.</p>
    </div>
    <div class="glass">
      <h2>Margin per night order</h2>
      <p>All {len(night_weeks)} weeks since launch</p>
      <ul>{city_rows}</ul>
      <div class="strip">Weakest hour: {hour_label(worst)} to {hour_label(worst + 1)}<b>{m.rupees(night_hour[worst])}</b></div>
    </div>
  </div>
</section>""")


# ---------- 3. Filters (they change everything below) ----------
SINCE_LAUNCH = f"Since launch ({len(night_weeks)} weeks)"
ALL_WEEKS = f"All {len(week_name)} weeks"
week_choices = {SINCE_LAUNCH: night_weeks, ALL_WEEKS: list(week_name)}
week_choices.update({name: [w] for w, name in week_name.items()})
group_choices = {"Both groups": None, "Free delivery": "free_delivery", "Control (pays the fee)": "control"}

f1, f2, f3, f4 = st.columns(4)
city = f1.selectbox("City", ["All cities"] + sorted(orders.city.unique()), key="city")
band = f2.selectbox("Hour band", ["All hours"] + m.BANDS, key="band")
week = f3.selectbox("Week", list(week_choices), key="week")
group = f4.selectbox("Experiment group", list(group_choices), key="group")

city = None if city == "All cities" else city
band = None if band == "All hours" else band
weeks = week_choices[week]
group = group_choices[group]

# A store's night cost is shared by both groups, so it cannot be split between them.
# When one group is chosen we leave store cost out and say so in the label.
if group:
    cost = cost.head(0)                               # an empty table: no store cost
MARGIN = "Margin per order, before store cost" if group else "Margin per order"

chosen = m.pick(orders, city, band, weeks, group)
chosen_cost = m.pick(cost, city, band, weeks)

if chosen.empty:
    st.info(f"No orders match these filters. Night delivery started on {launch}, "
            "so pick a later week or a different hour band.")
    st.stop()


# ---------- 4. Top row: six numbers ----------
by_time = m.summarise(chosen, chosen_cost, ["time"])
rows = {time: by_time.loc[time] for time in ["Night", "Day"] if time in by_time.index}
if len(rows) == 2:
    rows["Both"] = m.summarise(chosen, chosen_cost, ["all"]).loc["All"]

TOP_ROW = [("Orders", "orders", m.commas), ("GMV, before refunds", "gmv", m.short_rupees),
           ("Average order value", "aov", m.rupees), (MARGIN, "margin_per_order", m.rupees),
           ("Repeat rate", "repeat_rate", "{:.2f}%".format), ("On time, own promise", "on_time", "{:.2f}%".format)]
boxes = ""
for label, column, write in TOP_ROW:
    lines = ""
    for i, (time, row) in enumerate(rows.items()):
        big = "lead" if i == 0 else ""                # the first line is the big number
        lines += f"<dd class='{time.lower()} {big}'><span>{time}</span>{write(row[column])}</dd>"
    boxes += f"<div class='kpi'><dt>{label}</dt>{lines}</div>"
st.html(f"<dl class='kpis'>{boxes}</dl>")

promise = orders.groupby("time").promised_minutes.max()
in_day_promise = 100 * (chosen.delivered_minutes <= promise.Day).groupby(chosen.time).mean()
fair = " and ".join(f"{value:.1f}% of {time.lower()} orders" for time, value in in_day_promise[::-1].items())
st.html(f"<p class='note'><strong>The night promise is {promise.Night} minutes and the day promise is "
        f"{promise.Day}.</strong> So the two on-time numbers cannot be compared directly. "
        f"Within {promise.Day} minutes, the riders delivered {fair}.</p>")


# ---------- 5. Four main charts ----------
left, right = st.columns(2)
with left.container(border=True, key="panel_city", height="stretch"):
    st.subheader(f"{MARGIN}, by city", anchor=False)
    margin_bars(m.summarise(chosen, chosen_cost, ["city", "time"]), "city")
    if not group:
        st.caption(f"Night store cost is ₹{m.commas(cost_per_night)} per store per night, "
                   "counted even on a night with no orders.")
with right.container(border=True, key="panel_hour", height="stretch"):
    st.subheader(f"{MARGIN}, by hour", anchor=False)
    hour_bars(m.summarise(chosen, chosen_cost, ["order_hour", "time"]))
    if not group:
        st.caption("Each store's night cost is split evenly over the 4 night hours. The even split is our choice.")

left, right = st.columns(2)
with left.container(border=True, key="panel_week", height="stretch"):
    st.subheader("Orders by week", anchor=False)
    weekly = m.summarise(m.pick(orders, city, band, None, group), cost.head(0), ["week", "time"])
    t = weekly.reset_index()
    t["starts"] = t.week.map(week_start).map(day_label)
    t["Week"] = t.week.map(week_name)
    fig = px.bar(t, x="starts", y="orders", color="time", color_discrete_map=COLOURS,
                 category_orders={"starts": [day_label(d) for d in week_start], "time": ["Day", "Night"]},
                 hover_data={"starts": False, "Week": True, "orders": ":,.0f"},
                 labels={"starts": "Week starting", "orders": "Orders", "time": ""})
    # Weeks outside the filter are faded, not hidden.
    for bars in fig.data:
        shown = t[t.time == bars.name].week.isin(weeks)
        bars.marker.opacity = [1 if s else 0.3 for s in shown]
    fig.update_xaxes(showgrid=False, dtick=4, tickangle=0)            # write every fourth week
    fig.update_yaxes(title=None)
    show(fig)
    st.caption(f"Always shows all {len(week_name)} weeks. Weeks outside your filter are faded.")
with right.container(border=True, key="panel_lift", height="stretch"):
    st.subheader("Extra night orders from free delivery, by week", anchor=False)
    lift = m.weekly_lift(orders, users, city).reset_index()
    lift["starts"] = lift.week.map(week_start).map(day_label)
    lift["up"], lift["down"] = lift.high - lift.lift, lift.lift - lift.low
    lift["label"] = lift.lift.map("{:+.1f}%".format).replace("-0.0%", "0.0%")
    lift["95% range"] = lift.low.map("{:+.1f}%".format) + " to " + lift.high.map("{:+.1f}%".format)
    ends = [lift.index[0], lift.index[-1]]                # write the number only on the first and last week
    fig = px.scatter(lift, x="starts", y="lift", error_y="up", error_y_minus="down",
                     text=lift.label.where(lift.index.isin(ends), ""),
                     hover_data={"lift": False, "label": True, "95% range": True},
                     labels={"starts": "Week starting", "label": "Extra night orders"})
    fig.update_traces(marker=dict(size=10, color=COLOURS["Night"]), textposition="top right",
                      textfont_color=INK, cliponaxis=False,
                      error_y=dict(color=COLOURS["Night"], thickness=2, width=0))
    fig.update_xaxes(showgrid=False, range=[-0.4, len(lift) - 0.1])       # room for the last label
    fig.update_yaxes(ticksuffix="%", title=None)
    show(fig)
    st.caption("Free-delivery group compared with the control group, per assigned user. Lines show the 95% range. "
               "If a line touches 0%, that week's effect is not certain. Only the city filter changes this chart.")


# ---------- 6. Drill-down: city, then store, then hour ----------
with st.container(border=True, key="panel_drill"):
    st.subheader("Drill down: city, then store, then hour", anchor=False)
    pick_city, pick_store = st.columns([2, 3])
    cities = sorted(chosen.city.unique())
    drill_city = pick_city.segmented_control("Pick a city", cities, default=cities[0],
                                             required=True, wrap=True, key="drill_city")
    in_city, in_city_cost = m.pick(chosen, drill_city), m.pick(chosen_cost, drill_city)

    stores = sorted(in_city.store_id.unique())
    store = pick_store.segmented_control(f"Pick a store in {drill_city}", stores, default=stores[0],
                                         required=True, wrap=True, key="drill_store")
    in_store = in_city[in_city.store_id == store]
    in_store_cost = in_city_cost[in_city_cost.store_id == store]

    left, right = st.columns(2, gap="large")
    with left:
        st.markdown(f"**{drill_city}, by store**")
        margin_bars(m.summarise(in_city, in_city_cost, ["store_id", "time"]), "store_id")
        st.caption("Stores with only a blue bar had no night orders.")
    with right:
        st.markdown(f"**{store}, by hour**")
        hour_bars(m.summarise(in_store, in_store_cost, ["order_hour", "time"]), height=100 + 56 * len(stores))


# ---------- 7. The same numbers as tables ----------
def table(data, first_column):
    """Show a summary as a plain table with readable headings."""
    t = data.reset_index()
    out = pd.DataFrame({first_column: t.iloc[:, 0], "Night or day": t.time, "Orders": t.orders.map(m.commas),
                        "GMV minus refunds": "₹" + t.net_gmv.map(m.commas), "Average order value": t.aov.map(m.rupees),
                        MARGIN: t.margin_per_order.map(m.rupees), "Repeat rate": t.repeat_rate.map("{:.1f}%".format),
                        "On time, own promise": t.on_time.map("{:.1f}%".format)})
    st.dataframe(out, hide_index=True)


with st.expander("See the same numbers as tables"):
    tabs = st.tabs(["City", "Hour", "Store", "Free-delivery lift"])
    with tabs[0]:
        table(m.summarise(chosen, chosen_cost, ["city", "time"]), "City")
    with tabs[1]:
        hours = m.summarise(chosen, chosen_cost, ["order_hour", "time"]).rename(index=hour_label, level=0)
        table(hours, "Hour")
    with tabs[2]:
        table(m.summarise(chosen, chosen_cost, ["store_id", "time"]), "Store")
    with tabs[3]:
        st.dataframe(lift[["starts", "label", "95% range"]], hide_index=True,
                     column_config={"starts": "Week starting", "label": "Extra night orders"})

with st.expander("How these numbers are worked out"):
    st.markdown(f"""
- **Night** is 12 am to 4 am, India time. Everything else is day. Night delivery started on {launch}.
- **Orders** are delivered orders only, after removing duplicates and test orders.
- **Margin per order** is our share of the goods value after discounts, plus the delivery fee, minus rider cost, packaging and night store cost.
- **Night store cost** is ₹{m.commas(cost_per_night)} per store per night, even on a night with no orders. It is left out when you pick one experiment group, because both groups share the same stores.
- **Repeat rate** is the share of customers who ordered 2 or more times inside your filters, so a single week always looks lower.
- **Refunds** are not taken off the margin. They are taken off in the tables, under "GMV minus refunds".
""")

st.html("<p class='credits'>Zippto Night Owl. Street picture drawn for this page. Data: Zippto Night Owl dataset, 16 weeks.</p>")
