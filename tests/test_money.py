import pytest

from ledger.errors import LedgerError
from ledger.money import format_cents, parse_amount


@pytest.mark.parametrize(
    ("text", "cents"),
    [
        ("0.01", 1),
        ("025", 2500),
        ("1", 100),
        ("25", 2500),
        ("25.5", 2550),
        ("25.50", 2550),
    ],
)
def test_parse_amount_ok(text, cents):
    assert parse_amount(text) == cents


@pytest.mark.parametrize(
    "text",
    [
        "",
        " 25",
        "25 ",
        "-1",
        ".5",
        "0",
        "0.00",
        "1,000",
        "1.234",
        "1e3",
        "25.",
        "２５",
        "abc",
    ],
)
def test_parse_amount_rejects(text):
    with pytest.raises(LedgerError):
        parse_amount(text)


@pytest.mark.parametrize(
    ("cents", "text"),
    [
        (0, "0.00"),
        (1, "0.01"),
        (5, "0.05"),
        (100, "1.00"),
        (2500, "25.00"),
        (2550, "25.50"),
    ],
)
def test_format_cents(cents, text):
    assert format_cents(cents) == text


def test_parse_and_format_round_trip():
    assert format_cents(parse_amount("12.5")) == "12.50"
