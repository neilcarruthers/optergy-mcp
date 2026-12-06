"""Name-based Haystack and Brick tagging for Optergy points.

Rules match common BAS abbreviations in object names/descriptions. Anything that
doesn't match stays untagged and is reported, so coverage can be worked toward 100%.
"""

from __future__ import annotations

import re

# (pattern, haystack markers, brick class)
RULES: list[tuple[str, list[str], str]] = [
    (r"\b(oat|oa temp|outside air temp|outdoor air temp)", ["outside", "air", "temp", "sensor"], "Outside_Air_Temperature_Sensor"),
    (r"\b(sat|dat|supply air temp|discharge air temp)", ["discharge", "air", "temp", "sensor"], "Supply_Air_Temperature_Sensor"),
    (r"\b(rat|return air temp)", ["return", "air", "temp", "sensor"], "Return_Air_Temperature_Sensor"),
    (r"\b(mat|mixed air temp)", ["mixed", "air", "temp", "sensor"], "Mixed_Air_Temperature_Sensor"),
    (r"\b(zn|zone|space|room)\s*(temp|t)\b.*\b(sp|setpoint|stpt)", ["zone", "air", "temp", "sp"], "Zone_Air_Temperature_Setpoint"),
    (r"\b(zn|zone|space|room)\s*(temp|t)\b", ["zone", "air", "temp", "sensor"], "Zone_Air_Temperature_Sensor"),
    (r"\b(hws|hwst|hw supply|heating water supply|boiler supply)\b.*\b(sp|setpoint)", ["hot", "water", "leaving", "temp", "sp"], "Hot_Water_Supply_Temperature_Setpoint"),
    (r"\b(hws|hwst|hw supply|heating water supply|boiler supply)", ["hot", "water", "leaving", "temp", "sensor"], "Hot_Water_Supply_Temperature_Sensor"),
    (r"\b(hwr|hwrt|hw return|heating water return|boiler return)", ["hot", "water", "entering", "temp", "sensor"], "Hot_Water_Return_Temperature_Sensor"),
    (r"\b(chws|chwst|chilled water supply)", ["chilled", "water", "leaving", "temp", "sensor"], "Chilled_Water_Supply_Temperature_Sensor"),
    (r"\b(chwr|chwrt|chilled water return)", ["chilled", "water", "entering", "temp", "sensor"], "Chilled_Water_Return_Temperature_Sensor"),
    (r"\b(dsp|duct static|static press)", ["duct", "air", "pressure", "sensor"], "Supply_Air_Static_Pressure_Sensor"),
    (r"\bco2\b", ["air", "co2", "sensor"], "CO2_Level_Sensor"),
    (r"\b(rh|humidity)\b", ["air", "humidity", "sensor"], "Relative_Humidity_Sensor"),
    (r"\b(boiler|blr).*(enable|en|s/s|start)", ["boiler", "enable", "cmd"], "Boiler_Command"),
    (r"\b(boiler|blr).*(status|sts|proof)", ["boiler", "run", "sensor"], "Status"),
    (r"\b(pump|pmp|p-\d|hwp|chwp).*(status|sts|proof|cs)", ["pump", "run", "sensor"], "Pump_Status"),
    (r"\b(pump|pmp|p-\d|hwp|chwp).*(s/s|start|cmd|enable)", ["pump", "run", "cmd"], "Pump_Command"),
    (r"\b(pump|pmp|hwp|chwp).*(speed|vfd|%)", ["pump", "speed", "cmd"], "Speed_Setpoint"),
    (r"\b(fan|sf|ef|rf).*(status|sts|proof|cs)", ["fan", "run", "sensor"], "Fan_Status"),
    (r"\b(fan|sf|ef|rf).*(s/s|start|cmd|enable)", ["fan", "run", "cmd"], "Fan_On_Off_Command"),
    (r"\b(valve|vlv|hwv|chwv).*(%|pos|cmd|output)?", ["valve", "cmd"], "Valve_Position_Command"),
    (r"\b(damper|dmpr|oad|rad).*", ["damper", "cmd"], "Damper_Position_Command"),
    (r"\b(occ|occupancy|occupied)\b", ["occupied"], "Occupancy_Status"),
    (r"\b(alarm|alm|fault|flt)\b", ["alarm"], "Alarm"),
    (r"\b(kwh|energy)\b", ["elec", "energy", "sensor"], "Energy_Sensor"),
    (r"\b(kw|power|demand)\b", ["elec", "power", "sensor"], "Electric_Power_Sensor"),
]
_COMPILED = [(re.compile(p, re.I), h, b) for p, h, b in RULES]
KIND = {"AI": ["sensor"], "BI": ["sensor"], "AO": ["cmd"], "BO": ["cmd"], "AV": [], "BV": []}


def tag(obj: str, name: str | None, description: str | None = None) -> dict:
    text = " ".join(x for x in (name, description) if x)
    for rx, hay, brick in _COMPILED:
        if rx.search(text):
            markers = sorted(set(["point", *hay, *KIND.get(obj.split("-")[0], [])]))
            return {"haystack": markers, "brick": f"brick:{brick}", "rule": rx.pattern}
    return {"haystack": ["point"], "brick": None, "rule": None}


def coverage(points: list[dict]) -> dict:
    tagged = [p for p in points if p.get("brick")]
    return {"points": len(points), "tagged": len(tagged),
            "percent": round(100 * len(tagged) / len(points), 1) if points else 0.0,
            "untagged": [f"{p['device']} {p['obj']} {p.get('name') or ''}".strip() for p in points if not p.get("brick")]}
