# How the cleaning and margin were built

Moved here word for word from CLAUDE.md. This work is finished and lives in `sql/01_clean.sql` and `sql/02_margin.sql`.

## Cleaning order (the order matters)
1. Load every column as text. Add a raw row number. Record the raw row count.
2. Profile first: null counts, distinct values of every text column, min and max of every number and date. List every problem before fixing any.
3. Fix city spellings, case and spaces with a mapping table. Show me every old to new pair.
4. Convert every timestamp to IST. Find out how UTC rows are marked (a Z or +00:00 suffix, a timezone column, a source column). Count UTC rows on the RAW table, before removing anything (Q11). Add 5 h 30 min to UTC rows only. Convert the delivered and refund timestamps too, not just the placed time.
5. Split refund rows (negative amounts) into their own table BEFORE removing duplicates. Here refund ids end in -R, so they never clash with the real order.
6. Remove duplicate order rows, keeping one per order. Compare after step 4, since the same order may appear once in UTC and once in IST. If two rows share an order_id but differ in other columns, show me examples first. Remove duplicate refund rows separately.
7. Remove test orders. Show me the rule used.
8. Keep delivered orders only.
9. Join refunds back to the ORIGINAL order. A refund takes the night or day label and the date of the order, not of the refund.

After each step log: rows before, rows removed or changed, rows after, reason. This becomes the M1 table.
For Q10, also log how many of the duplicates were test orders, refunds or undelivered, because the count changes if steps are reordered.

## Margin build-up
- After every join, check the order row count did not change.
- Night store cost: build a table of every night-operating store x every night since launch, left join the orders, and keep nights with zero orders. Sum the FULL cost, then divide by night orders. Never average it over only the nights that had orders. Check store opening and closing dates.
- Day orders carry no night store cost.
- For hour bands inside the night, split each store-night cost evenly over the 4 hours. Band totals must add up to the night total.
- Refunds: neither the brief's formula nor the cost sheet mentions them. Use the formula as written for the headline and show the version after refunds beside it.
- Show it as a ladder: GMV, minus discounts, net revenue, minus rider, minus packaging, margin before store cost, minus night store cost, final margin.
