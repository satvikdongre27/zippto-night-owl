# Is Zippto's night delivery making money?

Orders from {first_day} to {last_day}. Night delivery (12 am to 4 am) started on {launch_day}.

## 1. Summary

> **No. After all costs, each night order loses {night_loss}, while each day order makes {day_margin}.** Over {nights} nights, night delivery lost {night_total_loss} in total.

- **Why it loses.** A night order earns {night_before_store} after rider and packaging. But keeping a store open costs {store_cost_each} a night, however few orders come in. A store needs about {break_even} orders a night to cover that. The average was {per_store}.
- **Where.** {best_city} is close to break-even, losing {best_city_loss} on each night order. Mumbai loses {mumbai_loss}, Gurugram {gurugram_loss} and Hyderabad {hyderabad_loss}.
- **When.** Only the first hour, 12 am to 1 am, makes money ({best_hour_margin} per order), if store cost is split evenly over the 4 hours. The last hour, 3 am to 4 am, is the weakest. It loses {worst_hour_loss} per order.
- **Free delivery.** It raised night orders by {lift} (95% range {lift_low} to {lift_high}). The lift faded from {week_1_lift} in the first week to {last_week_lift} in the last. It also cut night margin by {margin_drop} per user, because Zippto gave up the delivery fee. There is an early sign that it brings in new customers, but not other users.
- **Next 4 weeks.** We expect about {forecast_night} night orders a night, or {forecast_per_store} per store. That is still below break-even.

This report gives the facts. The decision is in the [CFO memo](cfo_memo.md).

### Words used in this report

- **GMV:** the value of goods ordered, before discounts. **Net GMV** is GMV minus refunds.
- **AOV:** average order value, which is GMV divided by orders.
- **Contribution margin:** what is left from an order after rider, packaging and night store cost.
- **Control group:** users who did not get free night delivery, so we have something to compare with.
- **95% range:** the range the true answer is likely to be in. If a range for a change includes zero, we cannot be sure there was any change.
- **p-value:** how easily luck alone could give a gap this big. Below 0.05 is usually called a clear result.

## 2. Data quality

The raw file had {raw_rows} rows. After cleaning, **{clean_orders} delivered orders** were left. Every row that was removed is counted below.

{cleaning_table}

Three problems in this data would have changed the answer:

1. **Hidden duplicates.** Only {exact_copies} of the {duplicates} duplicates are exact copies. The other {hidden_copies} have a different city spelling or time format, so a simple "remove duplicates" misses them. We matched on the order number after fixing cities and times.
2. **Two clocks in one file.** {utc_rows} rows came from the old POS system in UTC, which is 5 h 30 min behind India. Left alone, {utc_wrong} clean orders would sit in the wrong night or day group.
3. **Refund times.** Every refund is stamped hours after its order. Using the refund's own time would put {refunds_wrong} of {refund_rows} refunds in the wrong group, so each refund follows its original order.

![Share of orders by hour, before and after fixing the UTC rows](charts/utc_fix.png)

*Share of orders in each hour. Before the fix, the old POS rows run hours early. After it, both systems show the same daily pattern, which tells us the fix is right.*

## 3. Unit economics

### From order value to margin

{ladder_table}

The night store cost is {store_cost_each} for each of the {night_stores} night stores on each of {nights} nights, {store_cost_total} in all. It is counted even if a store has no orders that night. In this data every store had at least {fewest_orders} orders every night.

The cost sheet does not say how to treat refunds, so the headline follows the brief's formula and leaves them out. The last two rows show both ways of counting them. Night delivery loses money in every version.

### By city

{city_table}

The cities earn about the same on each order. The difference is the number of orders sharing the store cost.

### By hour

{hour_table}

Each store's nightly cost is split evenly over the 4 hours. That split is our choice. A different split would move the loss between hours, but would not change the total.

![Night margin per order by city and by hour](charts/margin_night.png)

### Speed

Night orders look more punctual: {night_on_time} arrived on time, against {day_on_time} in the day. **These two numbers cannot be compared directly**, because the night promise is {night_promise} minutes and the day promise is {day_promise}. Within {day_promise} minutes, riders delivered {night_within_10} of night orders and {day_within_10} of day orders. So night delivery is slower, not faster.

### Every hour band, by city

{band_table}

Final margin per order. Night is the only part of the day that loses money, in every city. Day orders carry no night store cost.

## 4. The 12 answers

Each answer comes from a saved SQL query in `sql/questions` and was calculated again separately in Python. Both agree. The queries are in `docs/answers.md`.

{answers_table}

## 5. The free delivery experiment

On {assigned_on}, {assigned_users} users were split into two groups by chance. {free_users} got free night delivery. The other {control_users} (the control group) paid the normal night fee. We compare **every assigned user**, including those who never ordered at night. Leaving them out would break the fair comparison, because choosing to order at all is part of the result.

### Was the split fair?

- **Clean assignment:** {in_both_groups} users were in both groups, {assigned_twice} were assigned twice, and {not_in_customers} were missing from the customer list. Everyone was assigned on launch day.
- **Group sizes:** they fit an equal split (p = {groups_p}). The dataset does not state the planned split, so we assumed 50/50.
- **Cities:** the mix is the same in both groups (p = {city_p}).
- **Orders before launch:** {before_free} per user in the free group and {before_control} in control (p = {before_p}).
- **Sign-up date:** there is a small gap. Free delivery users had joined {signup_free} days before launch on average, and control users {signup_control} days (p = {signup_p}).

The sign-up gap is {signup_gap} days, which is tiny next to how much sign-up dates vary. When we allow for sign-up date, city and earlier orders, the lift is {adjusted_lift} (95% range {adjusted_low} to {adjusted_high}), almost the same as before. So the split is fair enough to trust.

### What changed

{results_table}

Every row is per assigned user, except the two marked with a star.

*\* Compares only people who chose to order at night. They are no longer two groups made by chance, so treat these rows as a description and not as proof.*

- **Conversion did not clearly change** ({conversion_change}). Across all users, there is no clear sign that free delivery brought in new night customers.
- **Frequency went up** ({frequency_lift}). People who already ordered at night ordered more often.
- **Average order value did not clearly change.**
- **Day orders did not clearly change**, so there is no sign that free delivery only moved day orders to the night.

### Did it pay for itself?

{experiment_margin_table}

No. A night order earned {earn_control} before store cost in the control group, but only {earn_free} with free delivery. To make up for the lost fee, free delivery users would have had to order {lift_needed} more. They ordered {lift} more. The store cost is the same with or without the offer, so it does not change the gap between the groups.

### Did the effect last?

![Extra night orders from free delivery in each week since launch](charts/weekly_lift.png)

No. This is a **novelty effect**: people try something new, then return to their old habits. The lift was {week_1_lift} in the first week and {last_week_lift} in the last (95% range {last_week_low} to {last_week_high}). A separate test shows it shrinking by {shrink} a week (p {shrink_p}). The {lift} average for the whole period therefore overstates what free delivery does today.

{weeks_table}

### What if free delivery stopped?

This estimate assumes every user would behave like the control group in their city.

{what_if_table}

On this estimate, only {what_if_best_city} would make money, at {what_if_best_margin} per night order. Mumbai would be close to break-even, and its range includes both a small profit and a small loss. The 95% range covers luck in who was in the control group. It does not cover habits changing after the offer ends.

### Would a smaller offer work?

**Free delivery above an order amount.** Zippto has not tested this, so we can only see what it would give away. Customers whose orders are already above the amount would get free delivery without changing anything.

{threshold_table}

To cover the {fee} fee it gives up, Zippto needs a customer to add about {top_up} of goods to the order. This data cannot tell us if they would.

**Free delivery for new customers only.** Here there is an early sign that it works. The table shows the share of users who ordered at night at least once.

{new_table}

More new customers ordered at night with free delivery. There was no clear change for the others. The gap between the two groups is unlikely to be luck alone (p = {new_gap_p}). Still, it is not proof, for three reasons. We looked at this split after seeing the main result. "New" only means no orders in the 8 weeks before launch, because the data does not go back further. And the test gave free delivery on every night order, not only the first one.

### What could make this result wrong

- **Shared stores and riders.** Both groups use the same stores. Extra free orders could slow down control orders, which would make the lift look bigger than it is.
- **People talk.** If control users heard about free delivery, some may have waited or ordered less.
- **Many measures.** We looked at several results. The main one was fixed in the brief. The others were not adjusted for checking many things at once.
- **A short test.** {weeks_live} weeks cannot show what happens after months, or in another season.
- **Delivered orders only.** Cancelled orders are left out, as the brief asks.

## 6. Bonus

### Forecast for the next 4 weeks

**About {forecast_night} night orders a night from {forecast_from} to {forecast_to}.** One night is likely to fall between {forecast_low} and {forecast_high}. The 4 weeks together should bring about {forecast_total} orders, likely between {forecast_total_low} and {forecast_total_high}.

![Night orders so far and the forecast with its likely range](charts/forecast.png)

**How it was made.** The forecast is the average of the last {forecast_window} nights. It is the same for every day of the week, because the days showed no real difference (p = {weekday_p}).

**How it was tested.** We hid the last 2 weeks, predicted them, and compared the result with a simple "same as last week" guess. The number of nights to average was chosen using only the 6 weeks before that.

{forecast_test_table}

The average was closer, so we used it. {nights_inside} of the 14 hidden nights fell inside its likely range.

**Only {weeks_live} weeks of night data exist.** The range covers normal ups and downs. It does not cover festivals, price changes, new stores, or an end to free delivery. The daily numbers for each date are in `docs/results/forecast.csv`.

### Do night users order more in the day?

No. Their day orders stayed about the same after night delivery started. This compares people who chose to order at night with people who did not, so it is not proof of cause.

{day_orders_table}

### Would a {late_fee} late night handling fee help?

A little, if customers accept it. It would apply to orders placed from 2 am to 4 am. The table covers {weeks_live} weeks. It assumes free delivery has ended and nobody stops ordering.

{late_fee_table}

It helps most where night delivery is already close to paying for itself. The decision is to charge it only in Bengaluru and Mumbai. Gurugram and Hyderabad would still lose money on every night order, and their trial needs more orders, not a higher price.

**Zippto has never tested this fee.** A customer who stops ordering costs more than the fee brings in. If more than about {late_fee_limit} of orders between 2 am and 4 am disappear, the fee loses money.

## 7. Limits

- **One cost for every store.** The cost sheet gives {store_cost_each} per store per night. Real costs may differ by city.
- **Average rider cost.** It is given by hour ({rider_night} per order at night), not for each trip.
- **Closing earlier.** The data does not say if a store would save part of its nightly cost by closing at 2 am, for example. So we cannot say what shorter hours would earn.
- **Refunds.** The headline leaves them out. If Zippto also loses its share of refunded orders, the night margin is {night_refund_margin}. If it loses the full refund, it is {night_full_refund_margin}.
- **Not measured.** The data says nothing about customers Zippto might lose by closing at night, staff safety, or what competitors do.
- **Short history.** There are only {weeks_live} weeks of night orders, and they include the launch period.

## How to check this report

Run `python build.py`, then `python make_report.py`. Every number here is filled in from the data and saved in `docs/results/numbers.json`. The checks are in `tests/checks.py`.
