"""Starter-style allowlist with one schema shared by Gemini and runtime validation."""

from dataclasses import dataclass
from typing import Annotated, Callable, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from tools.market import calculate_break_even, compare_indicators, rank_sampled_food, scan_competitors
from tools.retrieval import search_knowledge

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
MAX_MONEY = 100_000_000
Money = Annotated[float, Field(ge=0, le=MAX_MONEY, allow_inf_nan=False)]


class Inputs(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CompetitorInputs(Inputs):
    product: ShortText
    area: ShortText


class MenuRankingInputs(Inputs):
    area: ShortText


class IndicatorInputs(Inputs):
    indicator: Literal["population", "gdp_growth", "gdp_per_capita", "business_permits",
                       "food_service_permits", "food_service_establishments",
                       "food_service_employment", "food_service_revenue", "food_inflation",
                       "restaurant_inflation", "rice_inflation", "vegetable_inflation"]
    areas: Annotated[list[ShortText], Field(min_length=1, max_length=4)]
    years: Annotated[list[int], Field(max_length=5)] = Field(default_factory=list)


class BreakEvenInputs(Inputs):
    price: Money
    unit_cost: Money
    fixed_cost: Money
    period: ShortText


class RetrievalInputs(Inputs):
    query: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=1500)]


@dataclass(frozen=True)
class Tool:
    description: str
    inputs: type[Inputs]
    run: Callable

    def declaration(self, name):
        return {"name": name, "description": self.description,
                "parameters": self.inputs.model_json_schema()}


TOOLS = {
    "rank_sampled_food": Tool("Count recurring food categories in the sampled CDO menus. Supply Cagayan de Oro or a barangay.", MenuRankingInputs, rank_sampled_food),
    "scan_competitors": Tool("Scan a dated sample of CDO menus for direct or related products. Supply the product and CDO or a barangay; counts only describe the sample.", CompetitorInputs, scan_competitors),
    "compare_indicators": Tool("Exact published table values. Population: all 80 CDO barangays or CDO and Iligan city totals. GDP: CDO and Iligan. Permits: CDO, 2018–2022. Food-service establishments, jobs and revenue: Northern Mindanao, 2022 and 2024. Food, restaurant, rice and vegetable year-on-year consumer inflation: CDO, selected months in 2025 and 2026. Give one area and optionally select years for a time series.", IndicatorInputs, compare_indicators),
    "calculate_break_even": Tool("Compute break-even units using user-provided PHP selling price, variable cost per unit, fixed costs, and the period those costs cover. Ask for missing values.", BreakEvenInputs, calculate_break_even),
    "search_knowledge": Tool("Retrieve page-cited official PDF passages on local markets, site access and utilities, food sourcing and farm logistics, tourism, DTI business support, licensing, flood risk, census, inflation, food service, and historical permits. Use compare_indicators for exact table lookups and comparisons.", RetrievalInputs, search_knowledge),
}
