"""Read-only competitor and official indicator tools, plus deterministic arithmetic."""

import csv
from collections import Counter
from decimal import Decimal, ROUND_CEILING

from tools.evidence import BARANGAY_POPULATION, KNOWLEDGE, SOURCES, area_name, load, terms

SAMPLE_COVERAGE = (
    "Selected menu items from merchant, delivery, and directory pages. Coverage varies by barangay "
    "and branch. Written menus do not establish availability, customer traffic, or order volume."
)
with (KNOWLEDGE / "cdo_menu_observations.csv").open(encoding="utf-8", newline="") as stream:
    branches = {}
    for row in csv.DictReader(stream):
        branch = branches.setdefault((row["venue"], row["source_url"]), {
            "name": row["venue"], "area": row["barangay"] or None, "url": row["source_url"],
            "checked": row["checked"], "items": [],
        })
        branch["items"].append(row["menu_item"])
    SAMPLE = list(branches.values())
INDICATORS = load("indicators.json")
INDICATORS.insert(0, {
    "id": "population", "label": "Resident population", "unit": "people",
    "source": "census-barangay-table", "values": BARANGAY_POPULATION,
    "limit": "Resident population describes the census area. Foot traffic, spending, and product demand need separate evidence.",
})
FILLER = {"food", "product", "idea", "and", "with", "for", "the"}
FOOD_TYPES = {
    "rice dishes": {"rice"},
    "burgers": {"burger", "cheeseburger"},
    "chicken dishes": {"chicken"},
}


def rank_sampled_food(area):
    area = area_name(area)
    eligible = [row for row in SAMPLE
                if area == "Cagayan de Oro" or row["area"] == area]
    counts = Counter()
    matches = []
    for row in eligible:
        categories = {
            label for item in row["items"] for label, keywords in FOOD_TYPES.items()
            if terms(item) & keywords
        }
        if categories:
            counts.update(categories)
            matches.append((row, categories))
    if not counts:
        return {"status": "no_match", "summary": f"No comparable food categories were recorded for {area} in the menu sample."}

    top = max(counts.values())
    leaders = [label for label in FOOD_TYPES if counts[label] == top]
    answer = (
        f"In our sampled {area} menus, **{' and '.join(leaders)}** "
        f"{'tied for first' if len(leaders) > 1 else 'appeared most often'} "
        f"among the food categories we could group, appearing in **{top} of {len(eligible)} listings**. "
        "This sample cannot tell us what is most commonly served across all restaurants or what customers order most."
    )
    return {
        "status": "ok",
        "answer": answer,
        "summary": (
            "\n".join(f"{label.capitalize()}: {count} listings" for label, count in counts.most_common())
            + "\nEach listing counts once per category. Categories can overlap. Other items, including drinks, "
              "are outside this grouping. " + SAMPLE_COVERAGE
        ),
        "sources": [{"title": row["name"] + " · public menu", "url": row["url"],
                     "checked": row["checked"], "reference": "Sample observation"}
                    for row, categories in matches if categories.intersection(leaders)][:8],
    }


def scan_competitors(product, area):
    area = area_name(area)
    if area != "Cagayan de Oro" and area not in BARANGAY_POPULATION:
        return {"status": "unsupported", "summary": "The competitor sample only covers selected listings in Cagayan de Oro."}
    keywords = terms(product) - FILLER
    if not keywords:
        return {"status": "invalid", "summary": "Name a specific product or ingredient to scan."}

    eligible = [row for row in SAMPLE
                if area == "Cagayan de Oro" or row["area"] == area]
    matches = []
    for row in eligible:
        items = [(item, terms(item)) for item in row["items"]]
        direct = [item for item, words in items if keywords <= words]
        related = [item for item, words in items if keywords & words]
        if related:
            matches.append({**row, "match": "direct" if direct else "related", "items": direct or related})

    direct_count = sum(item["match"] == "direct" for item in matches)
    displayed = sorted(matches, key=lambda row: row["match"] != "direct")[:6]
    lines = [f"{area} · {len(eligible)} sample records checked in this area."]
    if not direct_count:
        lines.append(f"No direct match for {product} in this sample.")
    if len(displayed) < len(matches):
        lines.append(f"Showing {len(displayed)} of {len(matches)} matching records.")
    lines.extend(f"{row['name']} ({row['match']}) — {', '.join(row['items'])}." for row in displayed)
    lines.append(SAMPLE_COVERAGE)
    return {
        "status": "ok" if matches else "no_match",
        "summary": "\n".join(lines),
        "matches": displayed,
        "sample_size": len(eligible),
        "direct_count": direct_count,
        "sources": [{"title": row["name"] + " · public menu", "url": row["url"],
                     "checked": row["checked"], "reference": "Sample observation"} for row in displayed],
    }


def compare_indicators(indicator, areas, years=()):
    names = list(dict.fromkeys(area_name(area) for area in areas))
    if len(names) < len(areas):
        return {"status": "invalid", "summary": "Choose at least two distinct areas."}
    dataset = next((record for record in INDICATORS if record["id"] == indicator and (
        names == [record["area"]] if "area" in record else all(name in record["values"] for name in names)
    )), None)
    if not dataset:
        return {"status": "unsupported", "summary": (
            "The dataset has no compatible figures for those areas and that indicator. "
            "Population covers all CDO barangays and the CDO and Iligan city totals. "
            "Permit totals cover CDO. Food-service survey totals cover Northern Mindanao."
        )}
    source = SOURCES[dataset["source"]]
    if "area" in dataset:
        available = dataset["values"]
        periods = [period for period in available if not years or int(period.split("-")[0]) in years]
        if years and {int(period.split("-")[0]) for period in periods} != set(years):
            return {"status": "unsupported", "summary": f"Available periods for {dataset['label']} in {names[0]}: {', '.join(available)}.",
                    "sources": [source]}
        values = {year: available[year] for year in periods}
        heading = f"{dataset['label']} · {names[0]}"
    else:
        if years and {str(year) for year in years} != {source["period"]}:
            return {"status": "unsupported", "summary": f"These figures are available for {source['period']}.",
                    "sources": [source]}
        values = {name: dataset["values"][name] for name in names}
        heading = f"{dataset['label']} · {source['period']}"
    unit = dataset["unit"]
    amounts = (f"{value:,}{unit}" if unit == "%" else f"{value:,} {unit}" for value in values.values())
    rows = [f"{name}: {amount}" for name, amount in zip(values, amounts)]
    return {
        "status": "ok", "values": values, "unit": unit, "period": source["period"],
        "summary": "\n".join([heading, *rows, dataset["limit"]]),
        "sources": [source],
    }


def calculate_break_even(price, unit_cost, fixed_cost, period):
    sell, variable, fixed = (Decimal(str(value)) for value in (price, unit_cost, fixed_cost))
    margin = sell - variable
    if margin <= 0:
        return {"status": "no_margin", "summary": (
            f"At PHP {sell:,.2f} per unit and PHP {variable:,.2f} variable cost, "
            "each sale leaves no positive contribution toward fixed costs. "
            "There is no positive-margin break-even target under these inputs."
        )}
    units = int((fixed / margin).to_integral_value(rounding=ROUND_CEILING))
    return {
        "status": "ok", "units": units, "margin": str(margin),
        "summary": (
            f"Sell {units:,} whole units to cover PHP {fixed:,.2f} in fixed costs for {period}.\n"
            f"PHP {sell:,.2f} price − PHP {variable:,.2f} variable cost = PHP {margin:,.2f} contribution per unit. "
            "The estimate covers only the costs you included."
        ),
    }
