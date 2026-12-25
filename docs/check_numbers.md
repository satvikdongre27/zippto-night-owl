# Numbers to check your build against

All from the supplied dataset. "Since launch" is 28 Sep to 22 Nov 2026 (56 nights).

## Cleaning log (M1)
| Step | Rows affected | Rows left | Fix |
|---|---|---|---|
| Raw file | | 3,40,249 | |
| City spellings | 1,02,359 changed | 3,40,249 | 13 spellings mapped to 4 cities |
| UTC times | 1,02,224 changed | 3,40,249 | legacy_pos rows end in Z; added 5 h 30 min |
| Duplicates | 3,702 removed | 3,36,547 | Keep one row per order_id |
| Test orders | 900 removed | 3,35,647 | is_test = True (917 before duplicates were removed) |
| Refund rows | 10,005 moved out | 3,25,642 | Negative rows, id ends in -R; linked to the original order |
| Cancelled | 8,661 removed | **3,16,981** | Delivered orders only |

Traps in this data:
- Only 1,133 duplicates are exact copies. The other 2,569 differ in city spelling or time format, so a plain "remove duplicates" misses them.
- Leaving UTC times as they are puts 15,602 clean orders in the wrong night or day group.
- Every refund is stamped exactly 6 hours after its order. Using the refund's own time puts 4,303 of 10,005 refunds in the wrong group.
- After cleaning there are no missing cities, no missing customers, and no discount larger than its order.

## Margin per order since launch (M2)
| | Night | Day |
|---|---|---|
| GMV | 475.08 | 575.30 |
| Discount | -10.84 | -11.73 |
| Net revenue: 22% of (GMV - discount) + delivery fee | 113.71 | 138.99 |
| Rider | -58.00 | -34.81 |
| Packaging | -7.00 | -7.00 |
| Margin before store cost | 48.71 | 97.17 |
| Night store cost (16 stores x 56 nights x 2,300 = 20,60,800) | -70.23 | 0 |
| **Final margin** | **-21.52** | **+97.17** |

No store-night had zero orders (lowest 10, highest 66), so the "empty nights" rule does not change the answer here. Keep the check anyway.
If refunds are also taken off: night -24.36 (losing our 22% share) or -34.44 (losing the full refund). Night is negative in every version.

| City | Night orders per store per night | Margin per night order | Loss over 8 weeks |
|---|---|---|---|
| Bengaluru | 45.0 | -1.77 | 17,816 |
| Mumbai | 40.1 | -9.41 | 84,422 |
| Gurugram | 23.4 | -50.65 | 2,65,380 |
| Hyderabad | 22.6 | -52.14 | 2,63,896 |

Break-even is about 47 orders per store per night now.

| Hour | Orders | Margin before store cost | After store cost, split evenly over 4 hours |
|---|---|---|---|
| 00 | 12,281 | 48.85 | +6.90 |
| 01 | 8,796 | 48.20 | -10.38 |
| 02 | 5,303 | 48.93 | -48.22 |
| 03 | 2,963 | 49.24 | -124.64 |

The even split is our choice. The cost sheet spreads the cost over the whole night's orders.

## On-time (Q5)
Night looks better only because its promise is longer. Average delivery is 12.5 minutes at night and 9.1 in the day. Within 10 minutes: night 28.4%, day 66.6%.

## Experiment (M4). Script: notebooks/experiment.py
Randomisation looks fine: 21,098 vs 20,902 users (p = 0.34), same city mix (p = 0.49), same orders before launch (p = 0.83).

| Per assigned user unless stated | Free | Control | Change | 95% interval |
|---|---|---|---|---|
| Night orders | 0.7467 | 0.6501 | +14.9% | +10.0% to +19.7% |
| Placed any night order | 21.53% | 21.18% | +0.35 points | -0.43 to +1.14 (not significant) |
| Orders per night customer | 3.47 | 3.07 | +13.0% | +10.6% to +15.4% |
| Night AOV | 475.54 | 474.54 | +0.99 | -4.21 to +6.19 (not significant) |
| Night margin before store cost | 27.82 | 40.30 | -12.48 | -14.16 to -10.80 |
| Day + night margin before store cost | 364.37 | 371.84 | -7.47 | -13.77 to -1.16 |

Weekly lift: +36.6, +27.2, +12.0, +14.4, +10.2, +12.5, +7.5, -0.0 (%). This is a clear novelty effect: the lift is gone by week 8.
Free delivery made existing night customers order more often. It did not bring in new ones, and it lost money.

## If free delivery stopped (control group scaled to all users)
| City | Orders per store per night | Margin per night order | After losing 22% of refunds |
|---|---|---|---|
| Bengaluru | 42.6 | +7.90 | +4.88 |
| Mumbai | 36.7 | -0.74 | -3.71 |
| Gurugram | 21.1 | -47.92 | -50.94 |
| Hyderabad | 21.5 | -43.85 | -46.02 |

These are estimates with no interval calculated yet. Assumes demand stays at the control group's level.

## Bonus: do night users order more in the day?
No. Night users placed 3.44 day orders after launch and 3.45 before. Other users: 3.44 after, 3.40 before. This compares people who chose to order at night, so it is not proof of cause.
