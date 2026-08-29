# aiforesightreflex/services/bootstrap_service.py

import reflex as rx
from sqlmodel import select

from ..models import CompanyResearch
from ..universe import AI_FACTORY_CANDIDATE_UNIVERSE


def bootstrap_company_universe() -> int:
    """
    Populate the database with the initial AI Factory candidate
    universe if those companies do not already exist.

    Existing researched records are NEVER overwritten.

    Returns the number of newly inserted bootstrap companies.
    """

    inserted = 0

    with rx.session() as session:

        for candidate in AI_FACTORY_CANDIDATE_UNIVERSE:

            ticker = candidate[
                "ticker"
            ].strip().upper()

            existing = session.exec(
                select(
                    CompanyResearch
                ).where(
                    CompanyResearch.ticker
                    == ticker
                )
            ).first()

            if existing is not None:
                continue

            company = CompanyResearch(
                ticker=ticker,

                company_name=candidate[
                    "company_name"
                ],

                primary_infrastructure_role=candidate[
                    "role"
                ],

                # Research fields are intentionally empty/default.
                ai_factory_exposure=0.0,
                exposure_confidence=0.0,

                operating_margin=0.0,
                margin_score=0,

                moat_score=0.0,

                forecast_cagr=0.0,

                risk_level="Pending",
                risk_adjustment=1.0,

                tafgs_score=0.0,

                research_status="bootstrap",
            )

            session.add(
                company
            )

            inserted += 1

        session.commit()

    return inserted