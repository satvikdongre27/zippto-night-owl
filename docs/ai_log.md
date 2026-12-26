# AI note: where AI helped, how it was checked, and where it was wrong

## Where AI helped

- **Starter code.** AI wrote the starter code: the cleaning and margin SQL, the 12 queries, the pandas recheck and the experiment script.
- **Dashboard, forecast and report.** AI also wrote the dashboard, the forecast, the report builder, the checks, and the first draft of the report and the memo.
- **The decision.** AI suggested ending free delivery, stopping nights in Gurugram and Hyderabad, keeping Bengaluru, and a trial for Mumbai. The final decision is different. It adds a ₹9 late night handling fee in two cities, a trial for Gurugram and Hyderabad, and a smaller free delivery offer. AI then tested those changes on the data and listed their risks in the memo.

## How it was checked

- **Two ways.** All 12 answers were calculated in SQL and again separately in pandas (`tests/recheck_pandas.py`). Both match.
- **Known totals.** `tests/checks.py` checks that rows, orders, GMV, refunds and margin add up, and that the dashboard, report and memo match the answer table.
- **The page itself.** `tests/check_page.py` opens the dashboard and tries every filter, city and store.
- **By eye.** Every page of the PDFs and the main dashboard views were looked at for errors.
- **No typed results.** The numbers in the report and memo are filled in from `docs/results/numbers.json`, not typed.

## Where it was wrong

### 1. A sentence in the draft report was false

- **What the AI said:** leaving out users who never ordered at night "would make the offer look better than it was".
- **How it was caught:** the sentence was checked against the results. Leaving them out gives a lift of 13.0%, which is lower than the correct 14.9%.
- **Fix:** the report now says that leaving them out would break the fair comparison, because choosing to order at all is part of the result.
- **Effect:** wording only. No number changed.

### 2. A number was rounded twice

- **What the AI said:** free delivery lowers day + night margin by ₹7.46 per user.
- **How it was caught:** the report number was compared with `docs/check_numbers.md`, which says ₹7.47.
- **Why it happened:** the report script read a gap that was already rounded, then rounded it again.
- **Fix:** the script now subtracts the two group averages. The first version of this fix changed another number, the gap in average night order value, from ₹0.99 to ₹1.00. The same comparison caught that, and it was corrected too.
- **Effect:** ₹0.01 on each number. No conclusion changed.

### 3. The dashboard charts could get stuck

- **What the AI said:** the dashboard was tested and ready.
- **How it was caught:** a screen recording showed that dragging on a chart zoomed into one bar, with no way back. The AI had hidden the reset button but left zoom on. A later test found that this also blocked swiping on phones.
- **Fix:** zoom is now off on all 6 charts, and `tests/check_page.py` checks for it.
- **Effect:** no number changed.
