# aiforesightreflex/scoring/tafgs.py


def calculate_margin_score(
    operating_margin: float,
) -> int:
    """
    Project-defined Operating Margin Score.

    > 40%  = 5
    30-40% = 4
    20-30% = 3
    10-20% = 2
    < 10%  = 1
    """

    operating_margin = float(
        operating_margin
    )

    if operating_margin > 40:
        return 5

    if operating_margin >= 30:
        return 4

    if operating_margin >= 20:
        return 3

    if operating_margin >= 10:
        return 2

    return 1


def calculate_tafgs(
    moat_score: float,
    margin_score: int,
    forecast_cagr: float,
) -> float:
    """
    Original project formula:

    TAFGS =
        (Moat Score × Operating Margin Score)
        × Forecast AI-Driven Growth

    forecast_cagr is expressed as percentage points.

    Example:
        moat = 5
        margin = 5
        CAGR = 30

        TAFGS = 750
    """

    return round(
        float(moat_score)
        * int(margin_score)
        * float(forecast_cagr),
        2,
    )


def normalize_risk_adjustment(
    risk_adjustment: float,
) -> float:
    """
    Prevent malformed model output from creating
    unreasonable ranking multipliers.
    """

    value = float(
        risk_adjustment
    )

    return max(
        0.50,
        min(
            1.00,
            value,
        ),
    )


def apply_risk_adjustment(
    tafgs_score: float,
    risk_adjustment: float,
) -> float:

    adjustment = (
        normalize_risk_adjustment(
            risk_adjustment
        )
    )

    return round(
        float(tafgs_score)
        * adjustment,
        2,
    )


def calculate_risk_adjustment(
    discounts: dict[str, float],
) -> float:
    """Calculate a bounded multiplier from named risk discounts."""

    total_discount = sum(
        max(0.0, min(0.25, float(value or 0.0)))
        for value in discounts.values()
    )
    return normalize_risk_adjustment(1.0 - min(total_discount, 0.50))