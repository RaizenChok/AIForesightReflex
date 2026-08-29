import asyncio

from aiforesightreflex.graph import (
    app_graph,
)


async def main():

    state = {
        "company_ticker": "NVDA",
        "logs": [],
        "evidence": [],
    }

    print(
        "\nAIForesight Pipeline Debug\n"
    )

    try:

        async for update in (
            app_graph.astream(
                state
            )
        ):

            for (
                node_name,
                node_state,
            ) in update.items():

                print(
                    f"\n===== "
                    f"{node_name.upper()} "
                    f"====="
                )

                if isinstance(
                    node_state,
                    dict,
                ):

                    for log in (
                        node_state.get(
                            "logs",
                            [],
                        )
                    ):

                        print(
                            log
                        )

                    interesting_fields = [
                        "infrastructure_role",
                        "operating_margin",
                        "margin_score",
                        "source_count",
                        "ai_factory_exposure",
                        "moat_score",
                        "forecast_cagr",
                        "risk_level",
                        "risk_adjustment",
                        "tafgs_score",
                        "risk_adjusted_tafgs_score",
                        "validation_status",
                    ]

                    for field in (
                        interesting_fields
                    ):

                        if field in node_state:

                            print(
                                f"{field}: "
                                f"{node_state[field]}"
                            )

    except Exception as exc:

        print(
            "\n!!!!!!!! PIPELINE FAILED !!!!!!!!"
        )

        print(
            type(exc).__name__
        )

        print(
            str(exc)
        )

        raise


if __name__ == "__main__":

    asyncio.run(
        main()
    )