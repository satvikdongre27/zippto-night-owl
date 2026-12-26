"""Zippto Night Owl dashboard. Run: streamlit run app/streamlit_app.py

This file only does the page layout. All the maths is in metrics.py.
"""
from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
import metrics as m

COLOURS = {"Night": "#dd8330", "Day": "#7c8ef2"}      # amber = night, blue = day, on every chart
INK, TEXT, LINE = "#f4f3f0", "#d3d5db", "rgba(255, 255, 255, 0.1)"
CLEAR = "rgba(0, 0, 0, 0)"                            # see-through, so the photo shows behind the charts
TIP = "%{customdata[0]}<extra></extra>"                # when you point at a bar, show only our own text
REPO = "https://github.com/satvikdongre27/zippto-night-owl"

st.set_page_config(page_title="Zippto Night Owl", layout="wide")
st.html(Path(__file__).parent / "style.css")


@st.cache_resource(show_spinner="Loading orders")      # read the files once, then share them
def load():
    return m.load()


orders, cost, users = load()
all_cost = cost                                       # kept whole, because one filter below leaves store cost out


# ---------- 1. Small helpers ----------
def day_label(date):
    return f"{date.day} {date:%b}"                    # 28 Sep


def hour_label(hour):
    """0 becomes 12 am. The special space \u00a0 keeps the number and am or pm on one line."""
    return f"{hour % 12 or 12}\u00a0{'am' if hour < 12 else 'pm'}"


def show(fig, alt, height=300):
    """Give every chart the same clear look, then draw it. Screen readers read out the alt sentence.

    Zoom is off: the charts are small and complete, and one drag by mistake would hide most of the bars.
    """
    fig.update_layout(
        height=height, margin=dict(l=4, r=4, t=8, b=4), bargap=0.3, barcornerradius=4,
        paper_bgcolor=CLEAR, plot_bgcolor=CLEAR,
        font=dict(family="Wix Madefor Text, sans-serif", size=15, color=TEXT),
        legend=dict(orientation="h", y=1.04, yanchor="bottom", x=0, title=None),
        hoverlabel=dict(bgcolor="#14161a", bordercolor=LINE, align="left", font=dict(color=INK, size=14)),
        dragmode=False, xaxis_fixedrange=True, yaxis_fixedrange=True)
    fig.update_xaxes(gridcolor=LINE, zerolinecolor=TEXT, automargin=True, title=None,
                     ticks="outside", ticklen=6, tickcolor=CLEAR)      # a small gap above the labels
    fig.update_yaxes(gridcolor=LINE, zerolinecolor=TEXT, automargin=True, title=None)
    st.plotly_chart(fig, theme=None, config={"displayModeBar": False}, alt=alt)


def finding(sentence):
    """One plain sentence above a chart that says what to look at."""
    st.html(f"<p class='finding'>{sentence}</p>")


def best_and_worst(table, say):
    """For example: Night does best in Bengaluru and worst in Hyderabad."""
    night = table[table.index.get_level_values("time") == "Night"].margin_per_order
    if len(night) < 2:
        return "Amber is night. Blue is day."
    return f"Night does best {say(night.idxmax()[0])} and worst {say(night.idxmin()[0])}."


def margin_tip(place, row):
    """The box that opens when you point at a bar. For example: Bengaluru, day / Margin per order: ₹96.98 / 48,679 orders."""
    return f"{place}, {row.time.lower()}<br>{MARGIN}: {m.rupees(row.margin_per_order)}<br>{m.commas(row.orders)} orders"


def margin_bars(table, name, order, alt):
    """Night and day margin per order, one pair of bars for each city or store. Every bar carries its number."""
    t = table.reset_index()
    t["label"] = t.margin_per_order.map(m.rupees)
    t["tip"] = [margin_tip(row[name], row) for _, row in t.iterrows()]
    fig = px.bar(t, y=name, x="margin_per_order", color="time", text="label", barmode="group",
                 color_discrete_map=COLOURS, custom_data=["tip"],
                 category_orders={name: order, "time": ["Day", "Night"]}, labels={"time": ""})
    fig.update_traces(textposition="outside", textfont_color=INK, cliponaxis=False, hovertemplate=TIP)
    low, high = min(0, t.margin_per_order.min()), max(0, t.margin_per_order.max())
    space = 0.55 * (high - low)                       # room for the labels, on the left only if a bar goes left
    fig.update_xaxes(range=[low - space if low < 0 else 0, high + space], showgrid=False, showticklabels=False)
    fig.update_yaxes(showgrid=False, dtick=1)         # write every name
    fig.update_layout(legend_traceorder="reversed")
    show(fig, alt, height=76 + 56 * t[name].nunique())


def hour_bars(table, name, alt, height=300):
    """Margin per order for each hour. Night hours and every sixth hour carry a number, in whole rupees."""
    t = table.reset_index()
    t["hour"] = t.order_hour.map(hour_label)
    t["label"] = t.margin_per_order.map("{:.0f}".format).where((t.time == "Night") | (t.order_hour % 6 == 0), "")
    t["tip"] = [margin_tip(row.hour, row) for _, row in t.iterrows()]
    fig = px.bar(t, x="hour", y="margin_per_order", color="time", text="label",
                 color_discrete_map=COLOURS, custom_data=["tip"],
                 category_orders={"hour": [hour_label(h) for h in range(24)], "time": ["Night", "Day"]},
                 labels={"time": ""})
    fig.update_traces(textposition="outside", textfont=dict(color=INK, size=14), cliponaxis=False,
                      constraintext="none", hovertemplate=TIP)
    low, high = min(0, t.margin_per_order.min()), max(0, t.margin_per_order.max())
    space = 0.12 * (high - low)                       # room for the labels at both ends
    fig.update_xaxes(showgrid=False, dtick=6, tickangle=0)            # write every sixth hour
    fig.update_yaxes(range=[low - space, high + space], showgrid=False, showticklabels=False)
    with st.container(key=f"wide_{name}"):            # on phones style.css makes this wide enough to read, and you swipe
        show(fig, alt, height)
    st.html("<p class='swipe'>Swipe the chart to see every hour.</p>")
    st.caption("Numbers on the bars are rupees.")


week_start = pd.to_datetime(orders.order_date).groupby(orders.week).min()
week_name = {w: f"{day_label(d)} to {day_label(d + pd.Timedelta(days=6))}" for w, d in week_start.items()}
night_weeks = sorted(cost.week.unique())              # the weeks since night delivery launched
launch = day_label(week_start[night_weeks[0]])
last_day = pd.to_datetime(orders.order_date).max()
cost_per_night = 4 * cost.store_cost.max()            # the cost table is per hour, a night is 4 hours


# ---------- 2. Title and the answer so far (the filters do not change this part) ----------
launch_orders = m.pick(orders, weeks=night_weeks)
night_orders = launch_orders[launch_orders.is_night]
margin = m.summarise(launch_orders, cost, ["time"]).margin_per_order
night_city = m.summarise(night_orders, cost, ["city"]).sort_values("margin_per_order", ascending=False)
night_hour = m.summarise(night_orders, cost, ["order_hour"]).margin_per_order
worst = night_hour.idxmin()
city_order = list(night_city.index)                   # best to worst at night, the same order everywhere


def verdict(time, value):
    """For example: Each night order loses ₹21.52."""
    return f"Each {time.lower()} order {'loses' if value < 0 else 'makes'} {m.rupees(abs(value))}."


rows = ""
for name, row in night_city.iterrows():
    state = "Loses" if row.margin_per_order < 0 else "Makes"
    rows += (f"<li><i>{name[0]}</i><span>{name}<small>{m.commas(row.orders)} night orders</small></span>"
             f"<em class='{state.lower()}'>{state}</em><b>{m.rupees(row.margin_per_order)}</b></li>")

st.html(f"""
<section class="hero">
  <div class="mast"><strong>Zippto Night Owl</strong><span>{launch} to {day_label(last_day)} {last_day.year}</span>
    <nav aria-label="Go to"><a href="#decision">Test the decision</a><a href="{REPO}/blob/main/docs/cfo_memo.pdf" target="_blank">CFO memo</a>
    <a href="{REPO}/blob/main/docs/report.pdf" target="_blank">Report</a><a href="{REPO}" target="_blank">Code</a></nav></div>
  <div class="hero-grid">
    <div>
      <h1>{verdict("Night", margin.Night)}</h1>
      <p>{verdict("Day", margin.Day)} Both are after rider, packaging and night store cost.</p>
    </div>
    <div class="card">
      <h2>Margin per night order</h2>
      <p>All {len(night_weeks)} weeks since launch</p>
      <ul>{rows}</ul>
      <div class="worst"><span>Weakest hour: {hour_label(worst)} to {hour_label(worst + 1)}</span><b>{m.rupees(night_hour[worst])}</b></div>
    </div>
  </div>
</section>""")


# ---------- 3. Filters (they change everything below) ----------
SINCE_LAUNCH = f"Since launch ({len(night_weeks)} weeks)"
ALL_WEEKS = f"All {len(week_name)} weeks"
week_choices = {SINCE_LAUNCH: night_weeks, ALL_WEEKS: list(week_name)}
week_choices.update({name: [w] for w, name in week_name.items()})
group_choices = {"Both groups": None, "Free delivery": "free_delivery", "Control (pays the fee)": "control"}
NO_FILTER = {"city": "All cities", "band": "All hours", "week": SINCE_LAUNCH, "group": "Both groups"}


def clear_filters():
    st.session_state.update(NO_FILTER)


f1, f2, f3, f4 = st.columns(4)
city = f1.selectbox("City", ["All cities"] + sorted(orders.city.unique()), key="city")
band = f2.selectbox("Hour band", ["All hours"] + m.BANDS, key="band")
week = f3.selectbox("Week", list(week_choices), key="week")
group = f4.selectbox("Experiment group", list(group_choices), key="group",
                     help="Users were split into two groups by chance. One got free night delivery. The other, "
                          "called control, paid the normal fee.")
if [city, band, week, group] != list(NO_FILTER.values()):
    st.button("Clear filters", on_click=clear_filters)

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
with left.container(key="panel_city", height="stretch"):
    st.subheader(f"{MARGIN}, by city", anchor=False)
    by_city = m.summarise(chosen, chosen_cost, ["city", "time"])
    sentence = best_and_worst(by_city, lambda name: f"in {name}")
    finding(sentence)
    margin_bars(by_city, "city", city_order, f"Bar chart: {MARGIN}, by city. {sentence}")
with right.container(key="panel_hour", height="stretch"):
    st.subheader(f"{MARGIN}, by hour", anchor=False)
    by_hour = m.summarise(chosen, chosen_cost, ["order_hour", "time"])
    sentence = best_and_worst(by_hour, lambda hour: f"at {hour_label(hour)}")
    finding(sentence)
    hour_bars(by_hour, "all", f"Bar chart: {MARGIN}, by hour. {sentence}")

left, right = st.columns(2)
with left.container(key="panel_week", height="stretch"):
    st.subheader("Orders by week", anchor=False)
    if len(rows) > 1:
        finding(f"Night is {100 * rows['Night'].orders / rows['Both'].orders:.1f}% of all orders in your filter.")
    weekly = m.summarise(m.pick(orders, city, band, None, group), cost.head(0), ["week", "time"])
    t = weekly.reset_index()
    t["starts"] = t.week.map(week_start).map(day_label)
    t["tip"] = [f"{week_name[row.week]}<br>{m.commas(row.orders)} {row.time.lower()} orders" for _, row in t.iterrows()]
    fig = px.bar(t, x="starts", y="orders", color="time", color_discrete_map=COLOURS,
                 category_orders={"starts": [day_label(d) for d in week_start], "time": ["Day", "Night"]},
                 custom_data=["tip"], labels={"time": ""})
    fig.update_traces(hovertemplate=TIP)
    # Weeks outside the filter are faded, not hidden.
    for bars in fig.data:
        shown = t[t.time == bars.name].week.isin(weeks)
        bars.marker.opacity = [1 if s else 0.35 for s in shown]
    fig.update_layout(legend_traceorder="reversed")
    fig.update_xaxes(showgrid=False, dtick=4, tickangle=0)            # write every fourth week
    fig.update_yaxes(nticks=5)
    show(fig, "Bar chart: night and day orders in each week.")
    st.caption(f"Night delivery started on {launch}. Weeks outside your filter are faded.")
with right.container(key="panel_lift", height="stretch"):
    st.subheader("Extra night orders from free delivery", anchor=False)
    lift = m.weekly_lift(orders, users, city).reset_index()
    lift["starts"] = lift.week.map(week_start).map(day_label)
    lift["label"] = lift.lift.map("{:+.1f}%".format).replace("-0.0%", "0.0%")
    lift["95% range"] = lift.low.map("{:+.1f}%".format) + " to " + lift.high.map("{:+.1f}%".format)
    lift["tip"] = lift.week.map(week_name) + "<br>" + lift.label + " night orders<br>95% range: " + lift["95% range"]
    first, last = lift.label.iloc[0], lift.label.iloc[-1]
    finding(f"{first} in the first week, {last} in the last week.")
    fig = px.line(lift, x="starts", y="lift", markers=True, custom_data=["tip"])
    fig.update_traces(line=dict(color=COLOURS["Night"], width=3), marker_size=9, hovertemplate=TIP)
    # The soft band is the 95% range: draw its top edge, then fill down to its bottom edge.
    edge = dict(x=lift.starts, mode="lines", line_width=0, hoverinfo="skip", showlegend=False)
    fig.add_scatter(y=lift.high, **edge)
    fig.add_scatter(y=lift.low, fill="tonexty", fillcolor="rgba(221, 131, 48, 0.22)", **edge)
    fig.update_xaxes(showgrid=False, dtick=2, tickangle=0)            # write every second week
    fig.update_yaxes(ticksuffix="%", nticks=5)
    show(fig, f"Line chart: extra night orders from free delivery, by week. {first} in the first week, {last} in the last week.")
    st.caption("The soft band is the 95% range. Where it touches 0%, the effect is not certain. "
               "Only the city filter changes this chart.")


# ---------- 6. Test the decision (the filters do not change this part) ----------
def makes_or_loses(total):
    """For example: lose ₹6.32 lakh."""
    return f"{'lose' if total < 0 else 'make'} {m.short_rupees(abs(total))}"


with st.container(key="panel_decision"):
    st.subheader("Test the decision", anchor="decision")
    answer = st.empty()                               # filled in below, once we know the switches
    switches, results = st.columns([2, 3], gap="large")
    with switches:
        end_free = st.toggle("End free delivery for everyone", value=True, key="end_free")
        charge_fee = st.toggle(f"Charge a ₹{m.LATE_FEE} late night fee", value=True, key="charge_fee")
        st.caption(f"Only from 2 am to 4 am, and only in {' and '.join(m.FEE_CITIES)}.")
        lost = st.slider("Late orders lost because of the fee", 0, 30, 0, format="%d%%", disabled=not charge_fee, key="lost",
                         help="Nobody knows this number yet, because Zippto has never tested the fee. 0% is the best case.")
        stop_losing = st.toggle("Stop nights where a city still loses", value=True, key="stop_losing")

    today = m.try_decision(orders, all_cost, users)
    after = m.try_decision(orders, all_cost, users, end_free, charge_fee, lost / 100, stop_losing)
    answer.html(f"<p class='finding'>With these choices, night delivery would <strong>{makes_or_loses(after.total[~after.stopped].sum())}"
                f"</strong> over {len(night_weeks)} weeks. Today it {makes_or_loses(today.total.sum()).replace(" ", "s ", 1)}.</p>")

    widest = 1.05 * max(after.per_store.max(), after.needed.max())
    rows = ""
    for name in city_order:
        row = after.loc[name]
        state = "Stopped" if row.stopped else "Loses" if row.total < 0 else "Makes"
        rows += (f"<li><span>{name}<small>{row.per_store:.1f} orders per store a night, needs {row.needed:.1f}</small></span>"
                 f"<div class='bar'><i style='width: {100 * row.per_store / widest:.1f}%'></i>"
                 f"<u style='left: {100 * row.needed / widest:.1f}%'></u></div>"
                 f"<span class='step'><small>Today</small>{m.rupees(today.margin_per_order[name])}</span>"
                 f"<span class='step'><small>{'If kept' if row.stopped else 'After'}</small>{m.rupees(row.margin_per_order)}</span>"
                 f"<em class='{state.lower()}'>{state}</em></li>")
    with results:
        st.html(f"<ul class='choices'>{rows}</ul>")
        st.caption("Amounts are margin per night order. The bar is orders per store each night. "
                   "The white line is what a store needs to cover its night cost.")
    st.caption("This is an estimate. It assumes every user would order like the control group once free delivery ends, "
               "and that closing a city saves its full store cost. It leaves out the cost of the trials and of a free "
               "first order for new customers. The filters above do not change it.")


# ---------- 7. Drill-down: city, then store, then hour ----------
with st.container(key="panel_drill"):
    st.subheader("Drill down: city, then store, then hour", anchor=False)
    pick_city, pick_store = st.columns([2, 3])
    cities = [c for c in city_order if c in chosen.city.unique()]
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
        margin_bars(m.summarise(in_city, in_city_cost, ["store_id", "time"]), "store_id", stores,
                    f"Bar chart: {MARGIN}, by store in {drill_city}.")
        st.caption("Stores with only a blue bar had no night orders.")
    with right:
        st.markdown(f"**{store}, by hour**")
        hour_bars(m.summarise(in_store, in_store_cost, ["order_hour", "time"]), "store",
                  f"Bar chart: {MARGIN}, by hour in store {store}.", height=76 + 56 * len(stores))


# ---------- 8. The same numbers as tables ----------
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
- **Night store cost** is ₹{m.commas(cost_per_night)} per store per night, even on a night with no orders. We split it evenly over the 4 night hours, which is our own choice. It is left out when you pick one experiment group, because both groups share the same stores.
- **Repeat rate** is the share of customers who ordered 2 or more times inside your filters, so a single week always looks lower.
- **Extra night orders from free delivery** compares free-delivery users with control users, counting every user in each group.
- **Refunds** are not taken off the margin. They are taken off in the tables, under "GMV minus refunds".
""")

st.html("""<p class="credits">Photograph: <a href="https://commons.wikimedia.org/wiki/File:Night_Train.jpg" target="_blank">Night Train</a>
by Tiraspolsky, CC0. Turned round and darkened.</p>""")
