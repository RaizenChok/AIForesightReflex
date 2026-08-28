# aiforesightreflex/services/market_service.py


AI_FACTORY_SEGMENTS = {

    "Compute": {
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