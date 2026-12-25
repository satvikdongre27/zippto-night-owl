"""Second, separate calculation in pandas (no SQL). Run: python tests/recheck_pandas.py [raw folder]"""
import sys, json, pathlib, pandas as pd
raw = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else pathlib.Path(__file__).parents[1] / "data" / "raw"
d = pd.read_csv(raw / "orders.csv"); print("Q11", (d.source_system == "legacy_pos").sum())
utc = d.source_system.eq("legacy_pos")
t = pd.to_datetime(d.created_at.str.replace("T", " ").str.rstrip("Z")); d["t"] = t.where(~utc, t + pd.Timedelta(minutes=330))
n = len(d); d = d.drop_duplicates("order_id"); print("Q10", n - len(d))
st = pd.read_csv(raw / "stores.csv").set_index("store_id"); d["city"] = d.store_id.map(st.city)  # city from the store, not the spelling map
ref = d[d.status == "REFUNDED"]; ref = pd.Series(-ref.gmv.values, index=ref.order_id.str[:-2])
o = d[(d.status == "DELIVERED") & ~d.is_test].copy(); print("Q1", len(o))
o["ref"] = o.order_id.map(ref).fillna(0); assert abs(o.ref.sum() - ref.sum()) < 1e-6
p = o[o.t >= "2026-09-28"].copy(); p["night"] = p.t.dt.hour < 4; g = p.groupby("night")
print("Q2", (p.gmv - p.ref).groupby(p.city).sum().sort_values(ascending=False).round(2).to_dict())
print("Q3", round(100 * p.night.mean(), 2)); print("Q4", g.gmv.mean().round(2).to_dict())
print("Q5", (100 * (p.delivered_minutes <= p.promised_minutes).groupby(p.night).mean()).round(2).to_dict())
c = json.load(open(raw / "cost_sheet.json")); rc = pd.read_csv(raw / "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
p["m"] = .22 * (p.gmv - p.discount) + p.delivery_fee - p.t.dt.hour.map(rc) - c["packaging_cost_per_order"]
nights = p.t.dt.normalize().nunique(); per_store = nights * c["night_store_cost_per_store_per_night_inr"]
ns = st[st.night_enabled].groupby("city").size(); N = p[p.night]
print("Q6 night", round((N.m.sum() - ns.sum() * per_store) / len(N), 2), "day", round(p[~p.night].m.mean(), 2))
print("Q7", ((N.groupby("city").m.sum() - ns * per_store) / N.groupby("city").size()).round(2).sort_values().to_dict())
k = N.groupby("customer_id").size(); print("Q8", round(100 * (k >= 2).mean(), 2))
print("Q9", (100 * g.ref.sum() / g.gmv.sum()).round(2).to_dict())
e = pd.read_csv(raw / "experiment_assignment.csv"); e["k"] = e.customer_id.map(k).fillna(0); a = e.groupby("experiment_group").k.mean()
print("Q12", a.round(4).to_dict(), "lift", round(100 * (a.free_delivery / a.control - 1), 2))
