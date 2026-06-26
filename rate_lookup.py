# rate_lookup.py

ASSET_RATES = {
    # Generators
    "MDG75": {"billing": "daily_each", "rate": 75.00},
    "MMG": {"billing": "daily_each", "rate": 75.00},
    "MQ": {"billing": "daily_each", "rate": 95.00},
    "MQ25": {"billing": "daily_each", "rate": 95.00},
    "MQ70": {"billing": "daily_each", "rate": 95.00},
    "G50": {"billing": "daily_each", "rate": 75.00},
    "PP25": {"billing": "daily_each", "rate": 75.00},
    "MP25": {"billing": "daily_each", "rate": 75.00},

    # Lighting
    "wall lights": {"billing": "daily_each", "rate": 18.00},
    "wall light": {"billing": "daily_each", "rate": 18.00},
    "ELTM": {"billing": "daily_each", "rate": 87.00},
    "WELTM": {"billing": "daily_each", "rate": 87.00},
    "W-ELTM": {"billing": "daily_each", "rate": 87.00},
    "ELTQ": {"billing": "daily_each", "rate": 87.00},
    "SLT": {"billing": "unknown", "rate": None},
    "wmlt6": {"billing": "unknown", "rate": None},

    # Support equipment
    "FC 500": {"billing": "unknown", "rate": None},
    "containment": {"billing": "daily_each", "rate": 6.00},
    "containments": {"billing": "daily_each", "rate": 6.00},
    "Duck Pond Containment": {"billing": "daily_each", "rate": 6.00},
    "TransRack": {"billing": "daily_each", "rate": 50.00},

    # Shale bins
    "HiWall": {"billing": "daily_each", "rate": 50.00},
    "LoWall": {"billing": "daily_each", "rate": 50.00},

    # Power distribution
    "EXT": {"billing": "daily_each", "rate": 45.00},
    "50A Panel": {"billing": "daily_each", "rate": 36.00},
    "50A Distribution": {"billing": "daily_each", "rate": 36.00},
}

SERVICE_RATES = {
    "service": 330.00,
    "lube_filter": 330.00,
    "oil_change": 330.00,
    "filter_swap": 330.00,
}

MARKET_DISCOUNT = 0.05

LABOR_RATE_PER_HOUR = None
DRIVE_TIME_RATE_PER_HOUR = None
LOAD_UNLOAD_RATE_PER_HOUR = None


def get_asset_rate(asset_type: str):
    if not asset_type:
        return None

    key = asset_type.strip()

    if key in ASSET_RATES:
        return ASSET_RATES[key]

    normalized = key.lower()

    for rate_key, value in ASSET_RATES.items():
        if rate_key.lower() == normalized:
            return value

    return None


def get_service_rate(service_type: str):
    if not service_type:
        return None

    key = service_type.strip().lower()

    if key in SERVICE_RATES:
        return SERVICE_RATES[key]

    if "oil" in key or "filter" in key or "lube" in key:
        return SERVICE_RATES["service"]

    return None


def is_rate_known(asset_type: str) -> bool:
    rate_info = get_asset_rate(asset_type)

    if not rate_info:
        return False

    return rate_info.get("rate") is not None