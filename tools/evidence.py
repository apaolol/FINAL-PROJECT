"""Load the curated project snapshot and normalize search terms."""

import csv
import json
import re
from pathlib import Path

KNOWLEDGE = Path(__file__).resolve().parents[1] / "knowledge"
ALIASES = {
    "cdo": "Cagayan de Oro", "cagayan de oro": "Cagayan de Oro",
    "cagayan de oro city": "Cagayan de Oro",
    "iligan": "Iligan", "iligan city": "Iligan",
    "carmen": "Carmen", "upper carmen": "Carmen", "balulang": "Balulang",
    "kauswagan": "Kauswagan", "nazareth": "Nazareth",
    "northern mindanao": "Northern Mindanao", "region x": "Northern Mindanao",
    "region 10": "Northern Mindanao",
}


def load(name):
    return json.loads((KNOWLEDGE / name).read_text(encoding="utf-8"))


SOURCES = {record["id"]: record for record in load("sources.json")}

with (KNOWLEDGE / "cdo_population_2024.csv").open(encoding="utf-8", newline="") as stream:
    BARANGAY_POPULATION = {
        row["barangay"]: int(row["population_2024"]) for row in csv.DictReader(stream)
    }

for barangay in BARANGAY_POPULATION:
    ALIASES[barangay.casefold()] = barangay
    if barangay.startswith("Barangay "):
        number = barangay.removeprefix("Barangay ")
        ALIASES[f"brgy. {number}"] = barangay
        ALIASES[f"brgy {number}"] = barangay


def area_name(value):
    normalized = " ".join(value.split())
    key = normalized.casefold()
    plain = re.sub(r"^(?:barangay|brgy\.?)\s+", "", key)
    return ALIASES.get(key, ALIASES.get(plain, normalized))


def terms(value):
    return {word.removesuffix("s") if len(word) > 4 and word.endswith("s") else word
            for word in re.findall(r"[a-z0-9]+", value.casefold())}
