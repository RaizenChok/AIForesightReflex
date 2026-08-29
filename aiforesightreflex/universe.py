# aiforesightreflex/universe.py

"""
Bootstrap universe for AIForesight.

These entries exist so the dashboard can display an initial
AI Factory candidate universe immediately when the application
starts.

The research agents subsequently enrich and update these rows.

This is NOT the final ranking and these bootstrap records should
not be interpreted as completed AI research.
"""


AI_FACTORY_CANDIDATE_UNIVERSE = [

    # ========================================================
    # COMPUTE / SERVERS
    # ========================================================

    {
        "ticker": "NVDA",
        "company_name": "NVIDIA Corporation",
        "role": "Compute",
    },

    {
        "ticker": "AMD",
        "company_name": "Advanced Micro Devices, Inc.",
        "role": "Compute",
    },

    {
        "ticker": "DELL",
        "company_name": "Dell Technologies Inc.",
        "role": "Compute",
    },

    {
        "ticker": "HPE",
        "company_name": "Hewlett Packard Enterprise",
        "role": "Compute",
    },

    {
        "ticker": "SMCI",
        "company_name": "Super Micro Computer, Inc.",
        "role": "Compute",
    },

    # ========================================================
    # NETWORKING
    # ========================================================

    {
        "ticker": "AVGO",
        "company_name": "Broadcom Inc.",
        "role": "Networking",
    },

    {
        "ticker": "ANET",
        "company_name": "Arista Networks, Inc.",
        "role": "Networking",
    },

    {
        "ticker": "MRVL",
        "company_name": "Marvell Technology, Inc.",
        "role": "Networking",
    },

    {
        "ticker": "APH",
        "company_name": "Amphenol Corporation",
        "role": "Networking",
    },

    {
        "ticker": "COHR",
        "company_name": "Coherent Corp.",
        "role": "Networking",
    },

    {
        "ticker": "LITE",
        "company_name": "Lumentum Holdings Inc.",
        "role": "Networking",
    },

    {
        "ticker": "CIEN",
        "company_name": "Ciena Corporation",
        "role": "Networking",
    },

    # ========================================================
    # POWER INFRASTRUCTURE
    # ========================================================

    {
        "ticker": "ETN",
        "company_name": "Eaton Corporation plc",
        "role": "Power Infrastructure",
    },

    {
        "ticker": "GEV",
        "company_name": "GE Vernova Inc.",
        "role": "Power Infrastructure",
    },

    {
        "ticker": "CMI",
        "company_name": "Cummins Inc.",
        "role": "Power Infrastructure",
    },

    {
        "ticker": "HUBB",
        "company_name": "Hubbell Incorporated",
        "role": "Power Infrastructure",
    },

    {
        "ticker": "NVT",
        "company_name": "nVent Electric plc",
        "role": "Power Infrastructure",
    },

    # ========================================================
    # COOLING
    # ========================================================

    {
        "ticker": "VRT",
        "company_name": "Vertiv Holdings Co.",
        "role": "Cooling",
    },

    {
        "ticker": "JCI",
        "company_name": "Johnson Controls International plc",
        "role": "Cooling",
    },

    {
        "ticker": "TT",
        "company_name": "Trane Technologies plc",
        "role": "Cooling",
    },

    # ========================================================
    # ENGINEERING & CONSTRUCTION
    # ========================================================

    {
        "ticker": "PWR",
        "company_name": "Quanta Services, Inc.",
        "role": "Engineering & Construction",
    },

    {
        "ticker": "FIX",
        "company_name": "Comfort Systems USA, Inc.",
        "role": "Engineering & Construction",
    },

    {
        "ticker": "EME",
        "company_name": "EMCOR Group, Inc.",
        "role": "Engineering & Construction",
    },

    {
        "ticker": "ACM",
        "company_name": "AECOM",
        "role": "Engineering & Construction",
    },

    {
        "ticker": "J",
        "company_name": "Jacobs Solutions Inc.",
        "role": "Engineering & Construction",
    },
]

def get_bootstrap_candidate(
    ticker: str,
):
    """
    Return bootstrap metadata for a known AI Factory candidate.
    """

    normalized = (
        ticker
        .strip()
        .upper()
    )

    for candidate in (
        AI_FACTORY_CANDIDATE_UNIVERSE
    ):

        if (
            candidate[
                "ticker"
            ]
            .strip()
            .upper()
            == normalized
        ):

            return candidate

    return None