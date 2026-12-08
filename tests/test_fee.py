from decimal import Decimal

import pytest

from app.fee import calculate_fee


@pytest.mark.parametrize(
    "amount, expected_fee",
    [
        ("10.00", "2.00"),      # 3% is 0.30, so the minimum applies
        ("50.00", "2.00"),      # 3% is 1.50, so the minimum applies
        ("66.67", "2.00"),      # 3% is 2.0001, which rounds down to 2.00
        ("100.00", "3.00"),
        ("1000.00", "30.00"),
        ("66.84", "2.01"),      # 3% is 2.0052, just above the minimum, rounds to 2.01
        ("333.33", "10.00"),    # 3% is 9.9999, rounds up to 10.00
    ],
)
def test_calculate_fee(amount, expected_fee):
    assert calculate_fee(Decimal(amount)) == Decimal(expected_fee)


def test_float_input_is_rejected():
    with pytest.raises(TypeError):
        calculate_fee(100.0)
