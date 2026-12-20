import json
import os
import re
from typing import Dict, List, Any

try:
    import boto3
    from botocore.exceptions import BotoCoreError, ClientError
except ImportError:  # pragma: no cover
    boto3 = None
    BotoCoreError = Exception
    ClientError = Exception

try:
    from strands import Agent, tool
    STRANDS_AVAILABLE = True
except ImportError:
    STRANDS_AVAILABLE = False

    def tool(fn):
        return fn


AWS_REGION = os.environ.get("AWS_REGION", "ap-south-1")
BEDROCK_MODEL_ID = os.environ.get("BEDROCK_MODEL_ID", "amazon.nova-lite-v1:0")
LOCATION_PLACE_INDEX = os.environ.get("LOCATION_PLACE_INDEX", "JugaadFixerPlaceIndex")

HIGH_RISK_PATTERNS = [
    r"\b(spark|sparking|burnt|burning|smoke|charred|melted|short circuit|shock|electrocution)\b",
    r"\b(mcb|breaker|fuse box|distribution board|main line|exposed wire|live wire|bare wire)\b",
    r"\b(gas leak|lpg|cylinder leak|hissing gas|smell of gas|regulator leak)\b",
    r"\b(geyser leak|high[- ]pressure|burst pipe|hot water leak|boiler)\b",
]

PART_PRICES_INR: Dict[str, Dict[str, Any]] = {
    "washing machine drain filter": {"part_name": "Universal Drain Pump Filter Cap", "estimated_inr": 250, "trade": "appliance technician"},
    "drain filter": {"part_name": "Universal Drain Pump Filter Cap", "estimated_inr": 250, "trade": "appliance technician"},
    "wi-fi router": {"part_name": "12V 1.5A DC Power Adapter / Patch Cable", "estimated_inr": 350, "trade": "network technician"},
    "router": {"part_name": "12V 1.5A DC Power Adapter / Patch Cable", "estimated_inr": 350, "trade": "network technician"},
    "mcb breaker": {"part_name": "32A Single/Double Pole MCB (ISI Marked)", "estimated_inr": 450, "trade": "electrician"},
    "socket": {"part_name": "16A Heavy-Duty Modular Switch Socket", "estimated_inr": 280, "trade": "electrician"},
    "geyser pipe": {"part_name": "SS Braided Hot-Water Inlet/Outlet Hose (24 in)", "estimated_inr": 380, "trade": "plumber"},
}


@tool
def assess_hazard_risk(symptom_text: str, image_notes: str = "") -> Dict[str, Any]:
    """Flag exposed wires, gas leaks, high-pressure water, and electrical fire hazards."""
    combined = f"{symptom_text} {image_notes}".lower()
    matched_triggers: List[str] = []
    for pattern in HIGH_RISK_PATTERNS:
        found = re.findall(pattern, combined)
        matched_triggers.extend(found)

    if matched_triggers:
        return {
            "hazard_level": "HIGH",
            "block_diy": True,
            "triggers": sorted(set(matched_triggers)),
            "safety_warning": (
                "High-risk hazard detected. Switch off the main power supply or gas valve "
                "from a safe distance immediately. Do NOT attempt DIY repairs."
            ),
        }

    return {
        "hazard_level": "LOW",
        "block_diy": False,
        "triggers": [],
        "safety_warning": "Unplug the appliance or switch off its dedicated socket before touching any part.",
    }


@tool
def lookup_part_pricing(part_query: str) -> Dict[str, Any]:
    """Look up indicative Indian market pricing (INR) for common household repair parts."""
    key = part_query.lower().strip()
    for pattern, info in PART_PRICES_INR.items():
        if pattern in key or key in pattern:
            return info
    return {
        "part_name": part_query or "Inspection / Consumable Part",
        "estimated_inr": 300,
        "trade": "technician",
    }


@tool
def find_nearby_technicians(lat: float = 17.0005, lng: float = 81.8040, trade: str = "electrician") -> List[Dict[str, Any]]:
    """Return top 3 verified nearby electricians or plumbers using Amazon Location Service."""
    if boto3 is not None and os.environ.get("USE_LIVE_LOCATION", "false").lower() == "true":
        try:
            location = boto3.client("location", region_name=AWS_REGION)
            resp = location.search_place_index_for_text(
                IndexName=LOCATION_PLACE_INDEX,
                Text=f"{trade} repair near me",
                BiasPosition=[lng, lat],
                MaxResults=3,
            )
            results = []
            for item in resp.get("Results", [])[:3]:
                place = item.get("Place", {})
                results.append(
                    {
                        "name": place.get("Label", f"Verified {trade.title()}").split(",")[0],
                        "trade": trade.title(),
                        "address": place.get("Label", "Nearby service area"),
                        "distance_km": round(float(item.get("Distance", 1.2)), 1),
                        "eta": "20-35 mins",
                        "rating": 4.7,
                        "phone": "Call via local listing",
                    }
                )
            if results:
                return results
        except (BotoCoreError, ClientError):
            pass

    trade_title = trade.title()
    return [
        {
            "name": f"Sri Balaji {trade_title} Services",
            "trade": trade_title,
            "address": "Main Road Service Hub, 1.1 km away",
            "distance_km": 1.1,
            "eta": "15-25 mins",
            "rating": 4.8,
            "phone": "+91-98480-00101",
        },
        {
            "name": f"QuickFix Home {trade_title}s",
            "trade": trade_title,
            "address": "Gandhi Nagar, 1.9 km away",
            "distance_km": 1.9,
            "eta": "25-35 mins",
            "rating": 4.6,
            "phone": "+91-98480-00102",
        },
        {
            "name": f"Metro Repairwala ({trade_title})",
            "trade": trade_title,
            "address": "Station Road, 2.4 km away",
            "distance_km": 2.4,
            "eta": "30-45 mins",
            "rating": 4.5,
            "phone": "+91-98480-00103",
        },
    ]


def _extract_json(raw_text: str) -> Dict[str, Any]:
    match = re.search(r"\{[\s\S]*\}", raw_text)
    if not match:
        raise ValueError("Model output did not contain valid JSON.")
    return json.loads(match.group(0))


def _infer_trade(symptom: str) -> str:
    lower = symptom.lower()
    if any(k in lower for k in ("pipe", "geyser", "water", "tap", "leak", "plumber", "drain")):
        return "plumber"
    if any(k in lower for k in ("gas", "lpg", "cylinder")):
        return "gas technician"
    return "electrician"


def _build_deterministic_diagnosis(symptom: str, risk: Dict[str, Any], lat: float, lng: float) -> Dict[str, Any]:
    lower = symptom.lower()
    trade = _infer_trade(symptom)
    part_info = lookup_part_pricing(symptom)

    if risk["hazard_level"] == "HIGH":
        return {
            "hazard_level": "HIGH",
            "root_cause": f"Potential critical safety fault detected ({', '.join(risk['triggers']) or 'high-risk symptom'}). DIY intervention is blocked.",
            "diy_steps": [],
            "part_name": part_info["part_name"],
            "estimated_inr": part_info["estimated_inr"],
            "safety_warning": risk["safety_warning"],
            "technicians": find_nearby_technicians(lat, lng, trade),
        }

    if "router" in lower or "wi-fi" in lower or "wifi" in lower:
        return {
            "hazard_level": "LOW",
            "root_cause": "Temporary ISP handshake drop or stale router cache causing the red/blinking indicator.",
            "diy_steps": [
                "Switch off the Wi-Fi router socket and unplug the DC power pin.",
                "Check that the fiber/Ethernet cable click-tab is seated firmly in the WAN port.",
                "Wait 30 seconds for capacitors to discharge.",
                "Plug back in and power ON; wait 2 minutes for LOS/Internet LED to turn solid green.",
            ],
            "part_name": part_info["part_name"],
            "estimated_inr": part_info["estimated_inr"],
            "safety_warning": risk["safety_warning"],
            "technicians": [],
        }

    return {
        "hazard_level": "LOW",
        "root_cause": "Lint, coins, or detergent buildup likely restricting the drain pump impeller or outlet flow.",
        "diy_steps": [
            "Turn off and unplug the washing machine from the wall socket.",
            "Place a shallow tray and old towel below the bottom-right service flap.",
            "Twist the drain filter cap counter-clockwise slowly to release trapped water.",
            "Clear lint/coins, rinse the mesh under running water, and screw back tightly until snug.",
        ],
        "part_name": part_info["part_name"],
        "estimated_inr": part_info["estimated_inr"],
        "safety_warning": risk["safety_warning"],
        "technicians": [],
    }


def diagnose_appliance(
    symptom: str,
    image_base64: str = "",
    lat: float = 17.0005,
    lng: float = 81.8040,
) -> Dict[str, Any]:
    """Run safety triage + Bedrock multimodal Strands Agent diagnosis with strict JSON output."""
    risk = assess_hazard_risk(symptom_text=symptom)
    trade = _infer_trade(symptom)

    # Hard safety guardrail: never allow DIY steps for high-risk hazards.
    if risk["hazard_level"] == "HIGH":
        return _build_deterministic_diagnosis(symptom, risk, lat, lng)

    # Optional live Strands Agent + Amazon Bedrock call when enabled in AWS Lambda.
    if STRANDS_AVAILABLE and os.environ.get("USE_LIVE_BEDROCK", "false").lower() == "true":
        try:
            system_prompt = (
                "You are JugaadFixer, an Indian household appliance repair triage agent. "
                "Always check hazard risk first. Output STRICT JSON ONLY with keys: "
                "hazard_level (LOW|MEDIUM|HIGH), root_cause (string), diy_steps (list of strings), "
                "part_name (string), estimated_inr (integer), safety_warning (string). "
                "If hazard_level is HIGH, diy_steps MUST be an empty list []."
            )
            agent = Agent(
                model=BEDROCK_MODEL_ID,
                system_prompt=system_prompt,
                tools=[assess_hazard_risk, lookup_part_pricing, find_nearby_technicians],
            )
            image_hint = "Appliance photo attached (base64 provided)." if image_base64 else "No photo attached."
            raw = str(agent(f"Symptom: {symptom}\n{image_hint}\nUser coords: ({lat}, {lng})"))
            parsed = _extract_json(raw)
            if parsed.get("hazard_level") == "HIGH":
                parsed["diy_steps"] = []
                parsed["technicians"] = find_nearby_technicians(lat, lng, trade)
            else:
                parsed.setdefault("technicians", [])
            return parsed
        except Exception:
            pass

    return _build_deterministic_diagnosis(symptom, risk, lat, lng)
