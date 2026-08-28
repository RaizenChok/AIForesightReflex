# aiforesightreflex/scoring/tafgs.py


def calculate_margin_score(
    operating_margin: float,
) -> int:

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
    Project-defined formula:

    TAFGS =
        (Moat Score × Operating Margin Score)
        × Forecast AI-Driven Growth
    """

    return (
        moat_score
        * margin_score
        * forecast_cagr
    )


def apply_risk_adjustment(
    tafgs_score: float,
    risk_adjustment: float,
) -> float:

    return (
        tafgs_score
        * risk_adjustment
    )