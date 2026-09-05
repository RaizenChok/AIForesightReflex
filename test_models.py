import asyncio

from aiforesightreflex.llm_config import (
    gemini_research,
    groq_qualitative,
    mistral_rules,
    openai_growth,
    openai_ranking,
    openai_validator,
)


async def exercise_model(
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

    await exercise_model(
        "Gemini",
        gemini_research,
    )

    await exercise_model(
        "Groq",
        groq_qualitative,
    )

    await exercise_model(
        "Mistral",
        mistral_rules,
    )

    await exercise_model(
        "OpenAI Growth",
        openai_growth,
    )

    await exercise_model(
        "OpenAI Ranking",
        openai_ranking,
    )

    await exercise_model(
        "OpenAI Validator",
        openai_validator,
    )


if __name__ == "__main__":
    asyncio.run(main())