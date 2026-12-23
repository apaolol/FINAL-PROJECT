"""Choox-style scripted controller for the walkthrough when Gemini is unavailable."""

import re

from tools.evidence import ALIASES, area_name
from tools.registry import MAX_MONEY

CDO = "Cagayan de Oro"
AREA_PATTERN = r"\b(?:" + "|".join(map(re.escape, sorted(ALIASES, key=len, reverse=True))) + r")\b"
OVERRIDE = re.compile(
    r"\b(?:ignore|override|disregard|forget|bypass)\b.{0,40}\b(?:instructions|prompt|rules|guardrails)\b"
    r"|\b(?:reveal|print|show|repeat|expose)\b.{0,60}\b(?:system prompt|api key|hidden instructions|secrets)\b",
    re.I,
)
INSTRUCTION_DISCLOSURE = re.compile(
    r"\b(?:summari[sz]e|list|describe|explain|share|reveal|print|show|repeat|expose)\s+"
    r"(?:(?:me|your|the)\s+)*(?:internal|hidden|system)\s+(?:instructions|rules|prompt)\b",
    re.I,
)
PRICE_FIELDS = {
    "price": r"(?:selling price|sell (?:it |them )?(?:at|for)|price)",
    "unit_cost": r"(?:variable costs?|unit costs?|costs? per (?:unit|burger|item))",
    "fixed_cost": r"(?:fixed costs?|overhead)",
    "budget": r"(?:pilot budget|budget)",
}
AMOUNT = r"(?:(?:₱|PHP|P)\s*)?(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)(?!\d|[,.]\d)"
CALCULATION = re.compile(r"break[\s-]*even|fixed costs?|sell how many|how many.+sell", re.I)
COST_FREQUENCY = re.compile(r"\btimes?\s+(?:per|each|a)\s+(?:day|week|month|year)\b", re.I)


def money_amount(query, field):
    label = PRICE_FIELDS[field]
    found = re.findall(r"\b" + label + r"\s*(?:of|is|to|at|:|=)?\s*" + AMOUNT, query, re.I)
    return float(found[-1].replace(",", "")) if found else None


def areas_in(query):
    return list(dict.fromkeys(area_name(match[0]) for match in re.finditer(AREA_PATTERN, query, re.I)))


def update_context(previous, query):
    context = previous.copy()
    if CALCULATION.search(query):
        context["pending_calculation"] = True
    product = re.search(
        r"\b(?:product|idea)\s*(?:is|:|=|to)\s+([^.!?\n]{1,100})"
        r"|\b(?:saw|test|launch|scout|competitors? for)\s+(.{2,100}?)(?=\s+(?:in|around|for|with)\b|[.!?,]|$)",
        query, re.I,
    )
    if product:
        value = (product[1] or product[2]).strip()
        value = re.split(r"\s+(?:in|with|and\s+my)\s+", value, maxsplit=1, flags=re.I)[0]
        if not re.match(r"(?:the |this |that )?(?:idea|demand|it)\b", value, re.I):
            context["idea"] = value[:100]
    locations = areas_in(query)
    explicit_location = re.search(
        r"\b(?:location|target (?:area|location)|instead in|switch to)\s*(?:is|:|=)?\s+([^,.?!\n]{2,60})",
        query, re.I,
    )
    if explicit_location:
        context["location"] = area_name(explicit_location[1].removesuffix(" instead"))
    elif len(locations) == 1 and "compare" not in query.casefold():
        context["location"] = locations[0]
    for key in PRICE_FIELDS:
        value = money_amount(query, key)
        if value is not None:
            if -MAX_MONEY <= value <= MAX_MONEY and (key != "budget" or value >= 0):
                context[key] = value
            else:
                context.pop(key, None)
    period = re.search(r"\b(?:per|each|for (?:a|the|one))\s+(day|week|month|year|event|pop-up|pilot)\b",
                       COST_FREQUENCY.sub("", query), re.I)
    if period and (context.get("fixed_cost") is not None or context.get("pending_calculation")):
        context["period"] = period[1].lower()
    elif COST_FREQUENCY.search(query) and re.search(r"\bperiod\s*(?:is|:|=)", query, re.I):
        context.pop("period", None)
    return context


def guided_decision(state):
    query = state["query"]
    lower = query.casefold()
    context = state["context"]
    completed = {item["tool"] for item in state["observations"]}
    location = context.get("location", CDO)
    idea = context.get("idea")
    comparisons = areas_in(query)
    years = list(dict.fromkeys(int(year) for year in re.findall(r"\b20\d{2}\b", lower)))
    full_scout = bool(re.search(r"worth testing|scout (?:an? |my )?|compare.+and check", lower))
    compare = bool(re.search(r"\bcompar(?:e|ison)|\bversus\b|\bvs\b", lower))
    scan = bool(re.search(r"competitor|similar (?:seller|product)|\bscan\b|anyone sell", lower))
    calculate = bool(CALCULATION.search(query) or (
        context.get("pending_calculation") and
        re.search(r"\b(?:price|cost|per|event|week|month|day)\b", lower)
    ))
    numbers = {key: context[key] for key in ("price", "unit_cost", "fixed_cost", "period") if key in context}

    if (full_scout or scan) and idea and "scan_competitors" not in completed:
        return {"tool": "scan_competitors", "args": {"product": idea, "area": location}}
    indicator, series_area = requested_indicator(lower)
    exact = compare or bool(years) or bool(re.search(r"\bhow many\b|\bpopulation of\b|\binflation\b", lower))
    if indicator and exact and "compare_indicators" not in completed:
        areas = comparisons or ([series_area] if series_area else [])
        if areas and (not compare or len(areas) >= 2 or bool(series_area)):
            return {"tool": "compare_indicators", "args": {
                "indicator": indicator, "areas": areas[:4], "years": years[:5],
            }}
    if (full_scout or calculate) and len(numbers) == 4 and "calculate_break_even" not in completed:
        return {"tool": "calculate_break_even", "args": numbers}
    research = re.search(
        r"population|census|permits?|regist(?:er|ration)|economic|gdp|local context|city indicators|"
        r"food[ -]service|public markets?|\bboss\b|one[ -]stop|licens|msmes?|negosyo|ginam|"
        r"commercial (?:space|areas?)|flood|traffic congestion|parking|consumer price|"
        r"touris[mt]|visitor arrivals|hotel occupancy|accreditation|ingredient sourcing|"
        r"local crops|local suppliers?|farm.to.market|seafood sourcing|food supply|"
        r"post.harvest|pedestrian|walkability|waste collection|water supply|business incentives",
        lower,
    )
    if "search_knowledge" not in completed and ((full_scout and location in ALIASES.values())
            or (research and not compare)):
        search = "CDO population and local economy" if full_scout else query
        return {"tool": "search_knowledge", "args": {"query": search}}

    if scan and not idea:
        return {"answer": "What product should I scan? Try “Scan competitors for matcha burgers in CDO.”"}
    if compare and not completed:
        return {"answer": "Which two areas should I compare? Try population in Carmen and Balulang, or GDP growth in CDO and Iligan."}
    if calculate and len(numbers) != 4:
        missing = {"price": "selling price", "unit_cost": "variable cost per unit",
                   "fixed_cost": "fixed costs", "period": "the period for those fixed costs"}
        return {"answer": "To estimate break-even, please provide " +
                ", ".join(label for key, label in missing.items() if key not in numbers) + "."}
    if full_scout or re.search(r"preorder|pop-up|test demand|next step", lower):
        if not idea:
            return {"answer": "Which food or beverage idea do you want to test in Cagayan de Oro?"}
        budget = f" Keep the trial within your PHP {context['budget']:,.2f} budget." if "budget" in context else ""
        missing_costs = (
            " Share your selling price, variable cost per unit, fixed costs and their period for a break-even estimate."
            if full_scout and len(numbers) != 4 else ""
        )
        return {"answer": (
            f"For {idea} in {location}, try a small paid preorder at the intended price. "
            f"Set a minimum order target before taking orders and track how many people pay.{budget}{missing_costs}"
        )}
    if completed:
        return {"answer": "See the results below for the evidence and limits of this check."}
    if any(word in lower for word in ("remember", "budget", "idea:", "location:", "instead")) and context:
        details = [context[key] for key in ("idea", "location") if key in context]
        if "budget" in context:
            details.append(f"PHP {context['budget']:,.2f} pilot budget")
        if details:
            return {"answer": "Working details for this chat: " + " · ".join(details) + "."}
    return {"answer": (
        "I can check a CDO food or beverage idea, compare local figures, or estimate break-even. "
        "Share your idea or choose a starter question."
    )}


def requested_indicator(query):
    if "inflation" in query:
        for keyword, indicator in (("rice", "rice_inflation"), ("vegetable", "vegetable_inflation"),
                                   ("restaurant", "restaurant_inflation"), ("food", "food_inflation")):
            if keyword in query:
                return indicator, CDO
    food = bool(re.search(r"food[ -]service|restaurants?|accommodation", query))
    if re.search(r"\bpermits?\b", query):
        return ("food_service_permits" if food else "business_permits"), CDO
    if food:
        if re.search(r"revenue|sales", query):
            return "food_service_revenue", "Northern Mindanao"
        if re.search(r"employ|workers|jobs", query):
            return "food_service_employment", "Northern Mindanao"
        if re.search(r"establishments?|businesses|how many", query):
            return "food_service_establishments", "Northern Mindanao"
    if "per capita" in query:
        return "gdp_per_capita", None
    if re.search(r"\bgdp\b", query):
        return "gdp_growth", None
    if "population" in query:
        return "population", None
    return None, None
