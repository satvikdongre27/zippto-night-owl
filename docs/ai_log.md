# AI log

Only real mistakes are listed here.

## 1. A number was rounded twice

- **What the AI said:** free delivery lowers day + night margin by ₹7.46 per user.
- **How it was caught:** the report number was compared with `docs/check_numbers.md`, which says ₹7.47.
- **Why it happened:** the report script read a gap that was already rounded, then rounded it again.
- **Fix:** the script now subtracts the two group averages. The first version of this fix changed another number, the gap in average night order value, from ₹0.99 to ₹1.00. The same comparison caught that, and it was corrected too.
- **Effect:** ₹0.01 on each number. No conclusion changed. `tests/checks.py` now checks the ₹7.47.

## 2. A sentence in the draft report was false

- **What the AI said:** leaving out users who never ordered at night "would make the offer look better than it was".
- **How it was caught:** the sentence was checked against the results. Leaving them out gives a lift of 13.0%, which is lower than the correct 14.9%.
- **Fix:** the report now says that leaving them out would break the fair comparison, because choosing to order at all is part of the result.
- **Effect:** wording only. No number changed.
