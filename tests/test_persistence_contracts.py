import json

from sqlmodel import Session, SQLModel, create_engine, select

from aiforesightreflex.models import (
    CompanyResearch,
    ForecastRevision,
    ResearchAgentOutput,
    ResearchSnapshot,
)


def test_audit_history_models_persist_run_outputs_and_revisions():
    engine = create_engine("sqlite://")
    SQLModel.metadata.create_all(engine)

    with Session(engine) as session:
        session.add(CompanyResearch(
            ticker="NVDA",
            research_status="complete",
            eligibility_status="eligible",
            score_provenance=json.dumps({"tafgs_score": [7]}),
        ))
        session.add(ResearchSnapshot(
            research_run_id=7,
            ticker="NVDA",
            node_name="growth_forecast",
            state_json='{"forecast_cagr": 30}',
        ))
        session.add(ResearchAgentOutput(
            research_run_id=7,
            ticker="NVDA",
            agent_name="growth_forecast",
            output_json='{"forecast_cagr": 30}',
        ))
        session.add(ForecastRevision(
            research_run_id=7,
            ticker="NVDA",
            base_cagr=30,
            upside_cagr=40,
            downside_cagr=15,
            prior_base_cagr=25,
        ))
        session.commit()

        assert len(session.exec(select(ResearchSnapshot)).all()) == 1
        assert len(session.exec(select(ResearchAgentOutput)).all()) == 1
        revision = session.exec(select(ForecastRevision)).one()
        assert revision.prior_base_cagr == 25
        company = session.exec(select(CompanyResearch)).one()
        assert json.loads(company.score_provenance)["tafgs_score"] == [7]
