# Night delivery: keep it where it can pay for itself

**To:** CFO  |  **From:** Night Owl project analyst  |  **Data:** {launch_day} to {last_day}

> **Decision: end free delivery for everyone, keep Bengaluru, and give the other cities a short trial with a clear pass mark.**

1. **Free delivery:** stop it for everyone. Offer it only on a new customer's first night order.
2. **Late night handling fee:** charge {late_fee} on orders placed from 2 am to 4 am, in Bengaluru and Mumbai only.
3. **Bengaluru:** keep night delivery.
4. **Mumbai:** run a 4-week trial after these changes.
5. **Gurugram and Hyderabad:** run a {trial_weeks}-week trial after these changes.

**Pass mark, in average orders per store per night: Mumbai {pass_mumbai}, Gurugram {pass_gurugram}, Hyderabad {pass_hyderabad}.** That covers the {store_cost_each} nightly store cost once customers pay the delivery fee and, in Mumbai, the handling fee. A city that does not pass stops night delivery.

## Evidence

1. **Night delivery loses money, mostly in two cities.** Each night order loses {night_loss}, and the total over {nights} nights is {night_total_loss}. Gurugram and Hyderabad cause {weak_cities_share} of that loss.
2. **Free delivery for everyone does not pay.** It raised night orders by {lift} (95% range {lift_low} to {lift_high}), but cut night margin by {margin_drop} per user. By week {weeks_live} the lift was {last_week_lift}. New customers may be the exception: {new_free} ordered at night, against {new_control} without the offer.
3. **Without that offer, Bengaluru can make money and Mumbai is close.** We estimate Bengaluru would earn {what_if_best_margin} per night order and Mumbai would lose {mumbai_loss_after}. Together that is about {kept_total} of profit over 8 weeks, before the handling fee.

## Risks

- **The {trial_weeks}-week trial will probably fail.** Stores in Gurugram and Hyderabad would get about {weak_per_store} orders a night. They need {growth_needed} more to pass, and no store there has reached its pass mark on any night so far. If orders do not grow, the trial costs about {trial_cost}, which would turn the first 8 weeks into a loss of about {first_8_weeks_loss} before the handling fee.
- **The {late_fee} handling fee has never been tested.** It could bring in about {late_fee_kept_total} over 8 weeks, and move Mumbai to a profit of {mumbai_with_fee} per night order. But if more than about {late_fee_limit} of those late orders stop, it loses money.
- **Mumbai may still lose money.** Before the fee, the likely range is {mumbai_low} to {mumbai_high} per night order.
- **The new customer result is an early sign, not proof.** We looked at this group after the main test, and that test gave free delivery on every order, not only the first. In Bengaluru and Mumbai the offer would cost about {offer_cost} over 8 weeks, which is not included above.
- **Customers may behave differently.** The estimates assume everyone will order like the control group. The data also does not show if closing a city saves its full store cost, or if customers would leave.

*Every number comes from the data. See the [full report](report.md).*
