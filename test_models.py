import asyncio

from aiforesightreflex.llm_config import (
    gemini_research,
    groq_qualitative,
    mistral_rules,
    openai_growth,
    openai_ranking,
    openai_validator,
)


async def test_model(
    name,
    model,
):

    print(f"\nTesting {name}...")

    try:

        response = await model.ainvoke(
            "Reply only with OK."
        )

        print(
            f"{name}: SUCCESS"
        )

        print(
            "Response:",
            response.content,
        )

    except Exception as exc:

        print(
            f"{name}: FAILED"
        )

        print(
            exc
        )


async def main():

    await test_model(
        "Gemini",
        gemini_research,
    )

    await test_model(
        "Groq",
        groq_qualitative,
    )

    await test_model(
        "Mistral",
        mistral_rules,
    )

    await test_model(
        "OpenAI Growth",
        openai_growth,
    )

    await test_model(
        "OpenAI Ranking",
        openai_ranking,
    )

    await test_model(
        "OpenAI Validator",
        openai_validator,
    )


if __name__ == "__main__":
    asyncio.run(main())