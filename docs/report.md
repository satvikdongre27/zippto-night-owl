# Is Zippto's night delivery making money?

Orders from 3 August 2026 to 22 November 2026. Night delivery (12 am to 4 am) started on 28 September 2026.

## 1. Summary

> **No. After all costs, each night order loses ₹21.52, while each day order makes ₹97.17.** Over 56 nights, night delivery lost ₹6,31,513 in total.

- **Why it loses.** A night order earns ₹48.71 after rider and packaging. But keeping a store open costs ₹2,300 a night, however few orders come in. A store needs about 47.2 orders a night to cover that. The average was 32.7.
- **Where.** Bengaluru is close to break-even, losing ₹1.77 on each night order. Mumbai loses ₹9.41, Gurugram ₹50.65 and Hyderabad ₹52.14.
- **When.** Only the first hour, 12 am to 1 am, makes money (+₹6.90 per order), if store cost is split evenly over the 4 hours. The last hour, 3 am to 4 am, is the weakest. It loses ₹124.64 per order.
- **Free delivery.** It raised night orders by 14.9% (95% range 10.0% to 19.7%). The lift faded from 36.6% in the first week to 0.0% in the last. It also cut night margin by ₹12.48 per user, because Zippto gave up the delivery fee. There is an early sign that it brings in new customers, but not other users.
- **Next 4 weeks.** We expect about 508 night orders a night, or 31.7 per store. That is still below break-even.

This report gives the facts. The decision is in the [CFO memo](cfo_memo.md).

### Words used in this report

- **GMV:** the value of goods ordered, before discounts. **Net GMV** is GMV minus refunds.
- **AOV:** average order value, which is GMV divided by orders.
- **Contribution margin:** what is left from an order after rider, packaging and night store cost.
- **Control group:** users who did not get free night delivery, so we have something to compare with.
- **95% range:** the range the true answer is likely to be in. If a range for a change includes zero, we cannot be sure there was any change.
- **p-value:** how easily luck alone could give a gap this big. Below 0.05 is usually called a clear result.

## 2. Data quality

The raw file had 3,40,249 rows. After cleaning, **3,16,981 delivered orders** were left. Every row that was removed is counted below.

| Step | Rows before | Rows affected | Rows after | What was done |
| --- | ---: | ---: | ---: | --- |
| Raw file |  |  | 3,40,249 | Every row as supplied |
| City spellings | 3,40,249 | 1,02,359 changed | 3,40,249 | 13 spellings turned into 4 city names |
| UTC times | 3,40,249 | 1,02,224 changed | 3,40,249 | Old POS rows were in UTC. Added 5 h 30 min to get India time |
| Duplicates | 3,40,249 | 3,702 removed | 3,36,547 | Kept one row for each order |
| Test orders | 3,36,547 | 900 removed | 3,35,647 | Removed rows marked as tests |
| Refund rows | 3,35,647 | 10,005 removed | 3,25,642 | Moved to their own table and linked to the original order |
| Cancelled orders | 3,25,642 | 8,661 removed | 3,16,981 | Kept delivered orders only |

Three problems in this data would have changed the answer:

1. **Hidden duplicates.** Only 1,133 of the 3,702 duplicates are exact copies. The other 2,569 have a different city spelling or time format, so a simple "remove duplicates" misses them. We matched on the order number after fixing cities and times.
2. **Two clocks in one file.** 1,02,224 rows came from the old POS system in UTC, which is 5 h 30 min behind India. Left alone, 15,602 clean orders would sit in the wrong night or day group.
3. **Refund times.** Every refund is stamped hours after its order. Using the refund's own time would put 4,303 of 10,005 refunds in the wrong group, so each refund follows its original order.

![Share of orders by hour, before and after fixing the UTC rows](charts/utc_fix.png)

*Share of orders in each hour. Before the fix, the old POS rows run hours early. After it, both systems show the same daily pattern, which tells us the fix is right.*

## 3. Unit economics

### From order value to margin

| Per order, since launch | Night | Day |
| --- | ---: | ---: |
| GMV (value of the goods) | ₹475.08 | ₹575.30 |
| Discount | −₹10.84 | −₹11.73 |
| **Net revenue**: 22% of (GMV - discount) + delivery fee | ₹113.71 | ₹138.99 |
| Rider | −₹58.00 | −₹34.81 |
| Packaging | −₹7.00 | −₹7.00 |
| **Margin before store cost** | ₹48.71 | ₹97.17 |
| Night store cost | −₹70.23 | ₹0.00 |
| **Final margin per order** | **−₹21.52** | **₹97.17** |
| If we also lose our 22% share of refunds | −₹24.36 | ₹94.88 |
| If we lose the full refund | −₹34.44 | ₹86.76 |

The night store cost is ₹2,300 for each of the 16 night stores on each of 56 nights, ₹20,60,800 in all. It is counted even if a store has no orders that night. In this data every store had at least 10 orders every night.

The cost sheet does not say how to treat refunds, so the headline follows the brief's formula and leaves them out. The last two rows show both ways of counting them. Night delivery loses money in every version.

### By city

| City | Night orders | Orders per store per night | Orders needed to break even | Margin per night order | Total over the period |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bengaluru | 10,070 | 45.0 | 46.6 | −₹1.77 | −₹17,816 |
| Mumbai | 8,973 | 40.1 | 47.9 | −₹9.41 | −₹84,422 |
| Gurugram | 5,239 | 23.4 | 48.2 | −₹50.65 | −₹2,65,380 |
| Hyderabad | 5,061 | 22.6 | 46.3 | −₹52.14 | −₹2,63,896 |

The cities earn about the same on each order. The difference is the number of orders sharing the store cost.

### By hour

| Hour | Night orders | Margin before store cost | Store cost per order | Final margin per order |
| --- | ---: | ---: | ---: | ---: |
| 12 am to 1 am | 12,281 | ₹48.85 | −₹41.95 | +₹6.90 |
| 1 am to 2 am | 8,796 | ₹48.20 | −₹58.57 | −₹10.38 |
| 2 am to 3 am | 5,303 | ₹48.93 | −₹97.15 | −₹48.22 |
| 3 am to 4 am | 2,963 | ₹49.24 | −₹173.88 | −₹124.64 |

Each store's nightly cost is split evenly over the 4 hours. That split is our choice. A different split would move the loss between hours, but would not change the total.

![Night margin per order by city and by hour](charts/margin_night.png)

### Speed

Night orders look more punctual: 80.31% arrived on time, against 66.58% in the day. **These two numbers cannot be compared directly**, because the night promise is 15 minutes and the day promise is 10. Within 10 minutes, riders delivered 28.4% of night orders and 66.6% of day orders. So night delivery is slower, not faster.

### Every hour band, by city

| Hour band | Bengaluru | Mumbai | Gurugram | Hyderabad | All cities |
| --- | ---: | ---: | ---: | ---: | ---: |
| 12 am to 4 am (night) | −₹1.77 | −₹9.41 | −₹50.65 | −₹52.14 | −₹21.52 |
| 4 am to 8 am | +₹100.88 | +₹96.56 | +₹95.82 | +₹99.90 | +₹98.44 |
| 8 am to 12 pm | +₹97.19 | +₹97.80 | +₹98.52 | +₹96.47 | +₹97.48 |
| 12 pm to 4 pm | +₹99.62 | +₹98.52 | +₹98.96 | +₹98.05 | +₹98.88 |
| 4 pm to 8 pm | +₹96.97 | +₹97.32 | +₹98.29 | +₹97.89 | +₹97.48 |
| 8 pm to 12 am | +₹94.44 | +₹95.52 | +₹95.43 | +₹95.72 | +₹95.17 |

Final margin per order. Night is the only part of the day that loses money, in every city. Day orders carry no night store cost.

## 4. The 12 answers

Each answer comes from a saved SQL query in `sql/questions` and was calculated again separately in Python. Both agree. The queries are in `docs/answers.md`.

| No. | Question | Answer |
| --- | --- | --- |
| 1 | Delivered orders after cleaning | 3,16,981 |
| 2 | Net GMV by city since launch, ranked | 1. Bengaluru ₹3,21,23,772<br>2. Mumbai ₹2,91,64,027<br>3. Gurugram ₹1,70,17,373<br>4. Hyderabad ₹1,68,15,853 |
| 3 | Night share of orders since launch | 16.89% |
| 4 | Average order value | Night ₹475.08, day ₹575.30 |
| 5 | Delivered within the promised time | Night 80.31%, day 66.58% (different promises, see section 3) |
| 6 | Contribution margin per order | Night −₹21.52, day ₹97.17 |
| 7 | City with the most negative night margin | Hyderabad, −₹52.14 per night order |
| 8 | Night repeat rate | 85.72% (7,687 of 8,968 night customers) |
| 9 | Refund rate | Night 2.72%, day 1.81% |
| 10 | Duplicate order rows removed | 3,702 |
| 11 | Raw rows stamped in UTC | 1,02,224 |
| 12 | Night orders per assigned user | Free delivery 0.7467, control 0.6501, lift +14.85% |

## 5. The free delivery experiment

On 28 September 2026, 42,000 users were split into two groups by chance. 21,098 got free night delivery. The other 20,902 (the control group) paid the normal night fee. We compare **every assigned user**, including those who never ordered at night. Leaving them out would break the fair comparison, because choosing to order at all is part of the result.

### Was the split fair?

- **Clean assignment:** 0 users were in both groups, 0 were assigned twice, and 0 were missing from the customer list. Everyone was assigned on launch day.
- **Group sizes:** they fit an equal split (p = 0.339). The dataset does not state the planned split, so we assumed 50/50.
- **Cities:** the mix is the same in both groups (p = 0.492).
- **Orders before launch:** 3.41 per user in the free group and 3.41 in control (p = 0.83).
- **Sign-up date:** there is a small gap. Free delivery users had joined 253.6 days before launch on average, and control users 256.6 days (p = 0.009).

The sign-up gap is 3.0 days, which is tiny next to how much sign-up dates vary. When we allow for sign-up date, city and earlier orders, the lift is 14.9% (95% range 10.3% to 19.5%), almost the same as before. So the split is fair enough to trust.

### What changed

| Measure | Free delivery | Control | Change | 95% range | p-value | Clear effect? |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| **Night orders per user** (main measure) | 0.7467 | 0.6501 | +14.9% | +10.0% to +19.7% | under 0.001 | Yes |
| Conversion (ordered at night at all) | 21.53% | 21.18% | +0.35 points | −0.43 to +1.14 points | 0.38 | No |
| Frequency (orders per night customer)* | 3.47 | 3.07 | +13.0% | +10.6% to +15.4% | under 0.001 | Yes |
| Average night order value* | ₹475.54 | ₹474.54 | +₹0.99 | −₹4.21 to +₹6.19 | 0.71 | No |
| Day orders per user | 3.45 | 3.42 | +1.0% | −0.8% to +2.7% | 0.28 | No |

Every row is per assigned user, except the two marked with a star.

*\* Compares only people who chose to order at night. They are no longer two groups made by chance, so treat these rows as a description and not as proof.*

- **Conversion did not clearly change** (+0.35 points). Across all users, there is no clear sign that free delivery brought in new night customers.
- **Frequency went up** (13.0%). People who already ordered at night ordered more often.
- **Average order value did not clearly change.**
- **Day orders did not clearly change**, so there is no sign that free delivery only moved day orders to the night.

### Did it pay for itself?

| Per assigned user | Free delivery | Control | Change | 95% range |
| --- | ---: | ---: | ---: | ---: |
| Night margin before store cost | ₹27.82 | ₹40.30 | −₹12.48 | −₹14.16 to −₹10.80 |
| Night margin after store cost | −₹21.25 | −₹8.77 | −₹12.48 | −₹14.16 to −₹10.80 |
| Day + night margin before store cost | ₹364.37 | ₹371.84 | −₹7.47 | −₹13.77 to −₹1.16 |

No. A night order earned ₹61.99 before store cost in the control group, but only ₹37.26 with free delivery. To make up for the lost fee, free delivery users would have had to order 66% more. They ordered 14.9% more. The store cost is the same with or without the offer, so it does not change the gap between the groups.

### Did the effect last?

![Extra night orders from free delivery in each week since launch](charts/weekly_lift.png)

No. This is a **novelty effect**: people try something new, then return to their old habits. The lift was 36.6% in the first week and 0.0% in the last (95% range −7.5% to +7.4%). A separate test shows it shrinking by 3.6% a week (p under 0.001). The 14.9% average for the whole period therefore overstates what free delivery does today.

| Week since launch | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Lift | +36.6% | +27.2% | +12.0% | +14.4% | +10.2% | +12.5% | +7.5% | 0.0% |
| 95% range, low end | +26.6% | +17.9% | +3.8% | +5.9% | +1.9% | +4.2% | −0.7% | −7.5% |
| 95% range, high end | +46.5% | +36.5% | +20.2% | +22.9% | +18.5% | +20.8% | +15.6% | +7.4% |

### What if free delivery stopped?

This estimate assumes every user would behave like the control group in their city.

| City | Orders per store per night | Margin per night order | 95% range | Total over 8 weeks |
| --- | ---: | ---: | ---: | ---: |
| Bengaluru | 42.6 | +₹7.90 | +₹4.81 to +₹10.98 | +₹75,430 |
| Mumbai | 36.7 | −₹0.74 | −₹4.53 to +₹3.05 | −₹6,086 |
| Gurugram | 21.1 | −₹47.92 | −₹56.13 to −₹39.71 | −₹2,26,502 |
| Hyderabad | 21.5 | −₹43.85 | −₹51.83 to −₹35.86 | −₹2,10,871 |

On this estimate, only Bengaluru would make money, at ₹7.90 per night order. Mumbai would be close to break-even, and its range includes both a small profit and a small loss. The 95% range covers luck in who was in the control group. It does not cover habits changing after the offer ends.

### Would a smaller offer work?

**Free delivery above an order amount.** Zippto has not tested this, so we can only see what it would give away. Customers whose orders are already above the amount would get free delivery without changing anything.

| Free delivery above | Night orders already above it | Fee given up per night order |
| --- | ---: | ---: |
| ₹300 | 78.4% | ₹19.61 |
| ₹500 | 36.6% | ₹9.16 |
| ₹700 | 13.7% | ₹3.43 |
| ₹1,000 | 2.9% | ₹0.73 |

To cover the ₹25.00 fee it gives up, Zippto needs a customer to add about ₹114 of goods to the order. This data cannot tell us if they would.

**Free delivery for new customers only.** Here there is an early sign that it works. The table shows the share of users who ordered at night at least once.

| Users | Free delivery | Control | Change | 95% range | p-value |
| --- | ---: | ---: | ---: | ---: | ---: |
| New: no orders in the 8 weeks before launch | 22.1% | 19.5% | +2.6 points | +0.5 to +4.7 points | 0.015 |
| Had ordered in those 8 weeks | 21.4% | 21.5% | 0.0 points | −0.9 to +0.8 points | 0.97 |

More new customers ordered at night with free delivery. There was no clear change for the others. The gap between the two groups is unlikely to be luck alone (p = 0.023). Still, it is not proof, for three reasons. We looked at this split after seeing the main result. "New" only means no orders in the 8 weeks before launch, because the data does not go back further. And the test gave free delivery on every night order, not only the first one.

### What could make this result wrong

- **Shared stores and riders.** Both groups use the same stores. Extra free orders could slow down control orders, which would make the lift look bigger than it is.
- **People talk.** If control users heard about free delivery, some may have waited or ordered less.
- **Many measures.** We looked at several results. The main one was fixed in the brief. The others were not adjusted for checking many things at once.
- **A short test.** 8 weeks cannot show what happens after months, or in another season.
- **Delivered orders only.** Cancelled orders are left out, as the brief asks.

## 6. Bonus

### Forecast for the next 4 weeks

**About 508 night orders a night from 23 November 2026 to 20 December 2026.** One night is likely to fall between 458 and 558. The 4 weeks together should bring about 14,210 orders, likely between 13,767 and 14,653.

![Night orders so far and the forecast with its likely range](charts/forecast.png)

**How it was made.** The forecast is the average of the last 14 nights. It is the same for every day of the week, because the days showed no real difference (p = 0.87).

**How it was tested.** We hid the last 2 weeks, predicted them, and compared the result with a simple "same as last week" guess. The number of nights to average was chosen using only the 6 weeks before that.

| Test on the 2 hidden weeks | Average miss per night | Total for 14 nights |
| --- | ---: | ---: |
| Average of the last 14 nights | 14.5 | 7,175 |
| Same as last week | 19.4 | 7,274 |
| What really happened |  | 7,105 |

The average was closer, so we used it. 13 of the 14 hidden nights fell inside its likely range.

**Only 8 weeks of night data exist.** The range covers normal ups and downs. It does not cover festivals, price changes, new stores, or an end to free delivery. The daily numbers for each date are in `docs/results/forecast.csv`.

### Do night users order more in the day?

No. Their day orders stayed about the same after night delivery started. This compares people who chose to order at night with people who did not, so it is not proof of cause.

| Day orders per user | 8 weeks before launch | 8 weeks after launch |
| --- | ---: | ---: |
| Ordered at night at least once | 3.45 | 3.44 |
| Never ordered at night | 3.40 | 3.44 |

### Would a ₹9 late night handling fee help?

A little, if customers accept it. It would apply to orders placed from 2 am to 4 am. The table covers 8 weeks. It assumes free delivery has ended and nobody stops ordering.

| City | Orders from 2 am to 4 am | Fee collected | Margin per night order without the fee | With the fee | Orders needed with the fee |
| --- | ---: | ---: | ---: | ---: | ---: |
| Bengaluru | 2,710 | ₹24,387 | +₹7.90 | +₹10.45 | 35.7 |
| Mumbai | 2,266 | ₹20,393 | −₹0.74 | +₹1.74 | 35.7 |
| Gurugram | 1,425 | ₹12,824 | −₹47.92 | −₹45.21 | 36.1 |
| Hyderabad | 1,403 | ₹12,629 | −₹43.85 | −₹41.22 | 34.9 |

It helps most where night delivery is already close to paying for itself. The decision is to charge it only in Bengaluru and Mumbai. Gurugram and Hyderabad would still lose money on every night order, and their trial needs more orders, not a higher price.

**Zippto has never tested this fee.** A customer who stops ordering costs more than the fee brings in. If more than about 13% of orders between 2 am and 4 am disappear, the fee loses money.

## 7. Limits

- **One cost for every store.** The cost sheet gives ₹2,300 per store per night. Real costs may differ by city.
- **Average rider cost.** It is given by hour (₹58.00 per order at night), not for each trip.
- **Closing earlier.** The data does not say if a store would save part of its nightly cost by closing at 2 am, for example. So we cannot say what shorter hours would earn.
- **Refunds.** The headline leaves them out. If Zippto also loses its share of refunded orders, the night margin is −₹24.36. If it loses the full refund, it is −₹34.44.
- **Not measured.** The data says nothing about customers Zippto might lose by closing at night, staff safety, or what competitors do.
- **Short history.** There are only 8 weeks of night orders, and they include the launch period.

## How to check this report

Run `python build.py`, then `python make_report.py`. Every number here is filled in from the data and saved in `docs/results/numbers.json`. The checks are in `tests/checks.py`.
