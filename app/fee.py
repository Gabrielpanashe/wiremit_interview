from decimal import ROUND_HALF_UP, Decimal

FEE_RATE = Decimal("0.03")
MINIMUM_FEE = Decimal("2.00")
CENT = Decimal("0.01")


def calculate_fee(amount: Decimal) -> Decimal:
    """Return the transfer fee: 3% of the amount, minimum USD 2.00, rounded to cents.

    The original function had four bugs:
    1. 0.3 is 30%, not 3%.
    2. `fee == 2` compares instead of assigning, so the minimum fee never applied.
    3. round(fee) rounds to whole dollars, losing the cents.
    4. float cannot hold cents exactly, and Python's round() uses banker's
       rounding (round-half-to-even) instead of the usual half-up.

    Range validation (10 to 1000) is not done here; the API schema does it.
    """
    # Refuse floats so inexact money values can never sneak in.
    if not isinstance(amount, Decimal):
        raise TypeError("amount must be a Decimal, not float or int")

    fee = max(amount * FEE_RATE, MINIMUM_FEE)
    return fee.quantize(CENT, rounding=ROUND_HALF_UP)
