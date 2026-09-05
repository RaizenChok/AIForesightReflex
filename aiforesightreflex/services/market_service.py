import os


AI_FACTORY_SEGMENTS = {

    "Compute": {
        "default_weight": 0.40,
        "description":
            "GPUs, AI accelerators and AI servers",

        "examples": [
            "GPU",
            "AI accelerator",
            "AI server",
            "compute platform",
        ],
    },

    "Networking": {
        "default_weight": 0.20,
        "description":
            "Ethernet, InfiniBand and optical networking",

        "examples": [
            "Ethernet",
            "InfiniBand",
            "switch",
            "optical",
            "transceiver",
        ],
    },

    "Power Infrastructure": {
        "default_weight": 0.20,
        "description":
            "Power generation and electrical infrastructure",

        "examples": [
            "generator",
            "UPS",
            "transformer",
            "switchgear",
        ],
    },

    "Cooling": {
        "default_weight": 0.10,
        "description":
            "AI data-center thermal management",

        "examples": [
            "liquid cooling",
            "chiller",
            "CRAH",
            "CDU",
        ],
    },

    "Engineering & Construction": {
        "default_weight": 0.10,
        "description":
            "Design, build and commissioning",

        "examples": [
            "engineering",
            "construction",
            "commissioning",
        ],
    },
}


def get_ai_factory_segments():
    return AI_FACTORY_SEGMENTS


def get_segment_weights() -> dict[str, float]:
    """Return normalized segment weights with optional environment overrides."""

    configured = {}
    for role, segment in AI_FACTORY_SEGMENTS.items():
        environment_name = (
            "AI_FACTORY_WEIGHT_"
            + role.upper().replace(" ", "_").replace("&", "AND")
        )
        raw_value = os.getenv(environment_name)
        try:
            configured[role] = (
                float(raw_value)
                if raw_value is not None
                else float(segment["default_weight"])
            )
        except ValueError:
            configured[role] = float(segment["default_weight"])

    total = sum(
        max(weight, 0.0)
        for weight in configured.values()
    )
    if total <= 0:
        return {
            role: float(segment["default_weight"])
            for role, segment in AI_FACTORY_SEGMENTS.items()
        }

    return {
        role: round(max(weight, 0.0) / total, 6)
        for role, weight in configured.items()
    }


def get_segment_weight(role: str) -> float:
    """Return the configured default spend share for an infrastructure role."""

    return get_segment_weights().get(role, 0.0)