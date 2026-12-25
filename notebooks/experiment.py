"""Free delivery vs control. Run build.py first, then: python notebooks/experiment.py
Unit = assigned user. Users with zero night orders stay in with a value of 0."""
import pathlib, duckdb, numpy as np, pandas as pd, statsmodels.api as sm
from scipy import stats
con = duckdb.connect(str(pathlib.Path(__file__).parents[1] / "zippto.duckdb"), read_only=True)
u = con.sql("""select e.customer_id, e.experiment_group as grp, c.city,
  count(*) filter (since_launch and is_night) as night_orders,
  count(*) filter (since_launch and not is_night) as day_orders,
  count(*) filter (not since_launch) as orders_before,
  coalesce(sum(margin_before_store) filter (since_launch and is_night), 0) as night_margin,
  coalesce(sum(margin_before_store) filter (since_launch), 0) as total_margin,
  coalesce(sum(gmv) filter (since_launch and is_night), 0) as night_gmv
from experiment e join customers c using (customer_id) left join order_margin m using (customer_id) group by all""").df()
F, C = u[u.grp == "free_delivery"], u[u.grp == "control"]

def compare(a, b, name):
    """Difference in means with a 95% interval (Welch), and an interval for the % lift (delta method)."""
    a, b = a.astype(float), b.astype(float)
    ma, mb, va, vb = a.mean(), b.mean(), a.var() / len(a), b.var() / len(b)
    d, se, r = ma - mb, np.sqrt(va + vb), ma / mb
    sr = np.sqrt(va / mb**2 + ma**2 * vb / mb**4)
    print(f"{name:32s} free {ma:9.4f}  control {mb:9.4f}  diff {d:+.4f} [{d-1.96*se:+.4f}, {d+1.96*se:+.4f}]"
          f"  lift {100*(r-1):+.1f}% [{100*(r-1-1.96*sr):+.1f}, {100*(r-1+1.96*sr):+.1f}]  p={2*stats.norm.sf(abs(d/se)):.2g}")

print("RANDOMISATION")
print("  group sizes", len(F), len(C), "p =", round(stats.chisquare([len(F), len(C)]).pvalue, 3))
print("  city mix p =", round(stats.chi2_contingency(pd.crosstab(u.grp, u.city))[1], 3))
compare(F.orders_before, C.orders_before, "orders before launch")
print("\nEFFECT SINCE LAUNCH")
compare(F.night_orders, C.night_orders, "night orders per user (primary)")
compare(F.night_orders > 0, C.night_orders > 0, "conversion")
compare(F[F.night_orders > 0].night_orders, C[C.night_orders > 0].night_orders, "orders per night customer")
compare(F.night_margin, C.night_margin, "night margin per user, pre-store")
compare(F.day_orders, C.day_orders, "day orders per user")
compare(F.total_margin, C.total_margin, "day+night margin per user")
def aov(x):   # ratio of sums, error grouped by user
    r = x.night_gmv.sum() / x.night_orders.sum()
    return r, np.sqrt(len(x) * (x.night_gmv - r * x.night_orders).var()) / x.night_orders.sum()
(a, sa), (b, sb) = aov(F), aov(C); se = np.hypot(sa, sb)
print(f"{'night AOV':32s} free {a:.2f}  control {b:.2f}  diff {a-b:+.2f} [{a-b-1.96*se:+.2f}, {a-b+1.96*se:+.2f}]")
print("\nNOVELTY: night orders per user by week since launch")
w = con.sql("""select customer_id, datediff('day', date '2026-09-28', order_date) // 7 + 1 as wk, count(*) as n
from orders where since_launch and is_night group by all""").df().pivot(index="customer_id", columns="wk", values="n")
w = u.set_index("customer_id")[["grp"]].join(w).fillna(0)
for k in range(1, 9): compare(w[w.grp == "free_delivery"][k], w[w.grp == "control"][k], f"week {k}")
L = w.reset_index().melt(id_vars=["customer_id", "grp"], var_name="wk", value_name="n")
L["free"] = (L.grp == "free_delivery").astype(float); L["wk"] = L.wk.astype(float) - 1; L["free_x_week"] = L.free * L.wk
m = sm.GLM(L.n.astype(float), sm.add_constant(L[["free", "wk", "free_x_week"]]), family=sm.families.Poisson()).fit(
    cov_type="cluster", cov_kwds={"groups": pd.factorize(L.customer_id)[0]})
print(f"  lift shrinks each week by {100*(1-np.exp(m.params['free_x_week'])):.1f}%, p = {m.pvalues['free_x_week']:.1g}")
