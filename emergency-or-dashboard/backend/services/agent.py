"""Conversational agent with tool-calling over scenario data."""

import json
import re

from models.schemas import ChatResponse
from services.analytics import compute_kpis, shelter_capacity_chart
from services.scenario import get_scenario, list_scenarios
from services.spatial import load_all_geojson, nearest_shelter, point_in_zones


def _get_scenario_data(scenario_id: str | None) -> dict:
    if scenario_id:
        scenario = get_scenario(scenario_id)
        if scenario:
            return scenario.data
    return load_all_geojson()


def _list_shelters_over_utilization(data: dict, threshold: float) -> list[dict]:
    shelters = data.get("shelters", {}).get("features", [])
    results = []
    for f in shelters:
        props = f.get("properties", {})
        cap = props.get("capacity", 1)
        occ = props.get("occupancy", 0)
        util = (occ / cap * 100) if cap else 0
        if util >= threshold:
            results.append({**props, "utilization_pct": round(util, 1)})
    return results


def _list_zones_by_level(data: dict, level: str) -> list[dict]:
    zones = data.get("zones", {}).get("features", [])
    return [f["properties"] for f in zones if f.get("properties", {}).get("level") == level]


def _list_assets_by_status(data: dict, status: str) -> list[dict]:
    return [a for a in data.get("assets", []) if a.get("status") == status]


def process_chat(message: str, scenario_id: str | None = None) -> ChatResponse:
    """Rule-based agent with tool-like responses. Uses LLM if API key available."""
    data = _get_scenario_data(scenario_id)
    msg = message.lower().strip()
    highlights: list[dict] = []
    tool_calls: list[str] = []

    # Shelter utilization query
    util_match = re.search(r"(\d+)\s*%", msg)
    if "shelter" in msg and ("capacity" in msg or "utilization" in msg or "over" in msg or "%" in msg):
        threshold = float(util_match.group(1)) if util_match else 80.0
        tool_calls.append(f"list_shelters(min_util={threshold})")
        shelters = _list_shelters_over_utilization(data, threshold)
        highlights.append({"layer": "shelters", "ids": [s["id"] for s in shelters]})
        if shelters:
            names = ", ".join(f"{s['name']} ({s['utilization_pct']}%)" for s in shelters)
            return ChatResponse(
                reply=f"Found {len(shelters)} shelter(s) at or above {threshold}% utilization: {names}.",
                highlights=highlights,
                tool_calls=tool_calls,
            )
        return ChatResponse(
            reply=f"No shelters are currently above {threshold}% utilization.",
            highlights=highlights,
            tool_calls=tool_calls,
        )

    # Mandatory zones
    if "mandatory" in msg and "zone" in msg:
        tool_calls.append("list_zones(level=mandatory)")
        zones = _list_zones_by_level(data, "mandatory")
        highlights.append({"layer": "zones", "ids": [z["id"] for z in zones]})
        pop = sum(z.get("population", 0) for z in zones)
        names = ", ".join(z["name"] for z in zones)
        return ChatResponse(
            reply=f"There are {len(zones)} mandatory evacuation zones affecting {pop:,} residents: {names}.",
            highlights=highlights,
            tool_calls=tool_calls,
        )

    # Asset status
    if "asset" in msg or "deployed" in msg or "damaged" in msg:
        status = "deployed" if "deployed" in msg else "damaged" if "damaged" in msg else "available"
        tool_calls.append(f"list_assets(status={status})")
        assets = _list_assets_by_status(data, status)
        highlights.append({"layer": "assets", "ids": [a["id"] for a in assets]})
        if assets:
            names = ", ".join(a["name"] for a in assets)
            return ChatResponse(
                reply=f"Found {len(assets)} {status} asset(s): {names}.",
                highlights=highlights,
                tool_calls=tool_calls,
            )
        return ChatResponse(
            reply=f"No assets with status '{status}'.",
            highlights=highlights,
            tool_calls=tool_calls,
        )

    # KPI summary
    if "kpi" in msg or "summary" in msg or "status" in msg or "overview" in msg:
        tool_calls.append("compute_kpis()")
        kpis = compute_kpis(data)
        return ChatResponse(
            reply=(
                f"System overview: {kpis.zone_count} evacuation zones ({kpis.mandatory_zones} mandatory), "
                f"{kpis.total_population_at_risk:,} population at risk, "
                f"{kpis.shelter_count} shelters with {kpis.shelter_utilization_pct}% utilization "
                f"({kpis.total_shelter_occupancy}/{kpis.total_shelter_capacity} capacity), "
                f"{kpis.asset_count} tracked assets, {kpis.hazard_event_count} historical hazard events."
            ),
            highlights=highlights,
            tool_calls=tool_calls,
        )

    # Scenarios list
    if "scenario" in msg and ("list" in msg or "compare" in msg or "saved" in msg):
        tool_calls.append("list_scenarios()")
        scenarios = list_scenarios()
        names = ", ".join(s.name for s in scenarios)
        return ChatResponse(
            reply=f"Saved scenarios ({len(scenarios)}): {names}.",
            highlights=highlights,
            tool_calls=tool_calls,
        )

    # Shelter capacity chart
    if "chart" in msg or "capacity" in msg:
        tool_calls.append("shelter_capacity_chart()")
        chart = shelter_capacity_chart(data.get("shelters", {}))
        over = [c for c in chart if c["utilization_pct"] > 80]
        highlights.append({"layer": "shelters", "ids": [c["id"] for c in over]})
        return ChatResponse(
            reply=f"Shelter capacity summary: {len(chart)} shelters tracked. "
            f"{len(over)} near or over 80% capacity.",
            highlights=highlights,
            tool_calls=tool_calls,
        )

    # Default help
    return ChatResponse(
        reply=(
            "I can help with evacuation planning. Try asking:\n"
            "• 'Which shelters are over 80% capacity?'\n"
            "• 'Show mandatory evacuation zones'\n"
            "• 'List deployed assets'\n"
            "• 'Give me a system overview'\n"
            "• 'List saved scenarios'"
        ),
        highlights=highlights,
        tool_calls=tool_calls,
    )


async def process_chat_with_llm(message: str, scenario_id: str | None = None) -> ChatResponse:
    """Optional LLM-enhanced chat when Anthropic API key is set."""
    from config import ANTHROPIC_API_KEY

    if not ANTHROPIC_API_KEY:
        return process_chat(message, scenario_id)

    try:
        import anthropic

        data = _get_scenario_data(scenario_id)
        kpis = compute_kpis(data)
        context = json.dumps({"kpis": kpis.model_dump(), "scenario_id": scenario_id}, indent=2)

        client = anthropic.Anthropic(api_key=ANTHROPIC_API_KEY)
        response = client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=500,
            system=(
                "You are an emergency management assistant for an evacuation planning dashboard. "
                "Answer concisely using the provided KPI context. "
                f"Context:\n{context}"
            ),
            messages=[{"role": "user", "content": message}],
        )
        reply = response.content[0].text if response.content else "No response."
        return ChatResponse(reply=reply, highlights=[], tool_calls=["llm_response"])
    except Exception:
        return process_chat(message, scenario_id)
