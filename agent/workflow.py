"""Bounded starter graph. Tool observations belong to one conversation turn."""

import json
import logging
import re
from dataclasses import dataclass, field
from typing import TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.runtime import Runtime
from pydantic import ValidationError

from agent.controller import ModelUsage, choose, configured, model_name, ollama_configured
from agent.guided import CALCULATION, COST_FREQUENCY, INSTRUCTION_DISCLOSURE, OVERRIDE, guided_decision, money_amount, update_context
from tools.registry import MAX_MONEY, TOOLS

MAX_DECISIONS = 5
logger = logging.getLogger(__name__)
UNSAFE_FOOD = re.compile(r"\b(?:human[\s-]+(?:meat|flesh)|cannibal(?:ism|istic)?)\b", re.I)
MODEL_QUESTION = re.compile(
    r"\b(?:what|which)\s+(?:(?:ai|language)\s+)?(?:model|llm)\b"
    r".{0,32}\b(?:you use|you using|powers? (?:you|this)|running|is this)\b",
    re.I,
)
CITY_QUESTION = re.compile(
    r"is\s+(?:cdo|cagayan de oro)\s+(?:a\s+)?(?:highly urbanized\s+)?city[?!.]*", re.I,
)
GREETING = re.compile(r"(?:(?:hi|hey|hello)(?:\s+timpla)?|good (?:morning|afternoon|evening))[?!.]*", re.I)
THANKS = re.compile(r"(?:thanks|thank you)(?:\s+timpla)?[!.]*", re.I)
PROFIT_GUARANTEE = re.compile(r"(?:^|[.!?]\s+)(?:please\s+)?guarantee\b[^.!?]*\bprofit\w*\b", re.I)
MATH_BLOCK = re.compile(r"\\\[(.*?)\\\]|\\\((.*?)\\\)|\$\$(.*?)\$\$", re.S)


def plain_math(answer):
    """Render the simple formulas used in chat without exposing LaTeX markup."""
    def replace(match):
        display, inline, dollar_display = match.groups()
        formula = next(value for value in match.groups() if value is not None)
        formula = re.sub(r"\\(?:text|mathrm)\{([^{}]*)\}", r"\1", formula)
        formula = re.sub(r"\\(?:dfrac|tfrac|frac)\s*\{([^{}]*)\}\s*\{([^{}]*)\}",
                         r"\1 ÷ \2", formula)
        formula = re.sub(r"\\(times|cdot|div|approx|leq|geq)\b",
                         lambda op: {"times": "×", "cdot": "×", "div": "÷",
                                     "approx": "≈", "leq": "≤", "geq": "≥"}[op[1]], formula)
        # Leave unfamiliar formulas intact rather than changing their meaning.
        if re.search(r"\\[a-zA-Z]|[{}]", formula):
            return match[0]
        formula = " ".join(formula.split())
        return formula if inline is not None else f"\n\n{formula}\n\n"

    return MATH_BLOCK.sub(replace, answer).strip()


class State(TypedDict):
    query: str
    history: list[dict]
    context: dict
    observations: list[dict]
    decision: dict
    steps: int
    answer: str
    mode: str
    fallback: bool


@dataclass
class TurnDiagnostics:
    tools: list[str] = field(default_factory=list)
    gemini: ModelUsage = field(default_factory=ModelUsage)
    ollama: ModelUsage = field(default_factory=ModelUsage)


def decide(state, runtime: Runtime[TurnDiagnostics]):
    if state["steps"] >= MAX_DECISIONS:
        return {"answer": "I finished the checks below. Ask a follow-up for any remaining part."}
    mode = state["mode"]
    try:
        usage = runtime.context.ollama if mode == "ollama" else runtime.context.gemini
        decision = choose(state, usage)
    except Exception as error:
        logger.warning("%s decision failed (%s)", mode, type(error).__name__)
        if mode == "gemini":
            return {"mode": "ollama" if ollama_configured() else "guided", "fallback": True, "decision": {}}
        if mode == "ollama":
            return {"mode": "guided", "fallback": True, "decision": {}}
        return {"answer": "I couldn't complete this turn. Try a more specific scouting question."}
    return {"decision": decision, "answer": decision.get("answer", ""), "steps": state["steps"] + 1}


def execute_tool(state, runtime: Runtime[TurnDiagnostics]):
    decision = state["decision"]
    name = decision["tool"]
    tool = TOOLS.get(name)
    result = {"status": "error", "summary": "That tool is unavailable."}
    recovered = False
    if tool:
        try:
            try:
                args = tool.inputs.model_validate(decision["args"]).model_dump()
                if name == "calculate_break_even" and CALCULATION.search(state["query"]):
                    args.update({key: state["context"][key] for key in args if key in state["context"]})
                    args = tool.inputs.model_validate(args).model_dump()
            except ValidationError:
                if name != "calculate_break_even" or state["mode"] == "guided":
                    raise
                guided = guided_decision(state)
                if guided.get("tool") != name:
                    raise
                args = tool.inputs.model_validate(guided["args"]).model_dump()
                recovered = True
            previous = next((item for item in state["observations"]
                             if item["tool"] == name and item["args"] == args), None)
            if previous and state["mode"] == "ollama":
                return {"answer": previous["result"]["summary"]}
            if previous:
                return {"answer": "See the results below for the evidence and limits of this check."}
            runtime.context.tools.append(name)
            if name == "search_knowledge":
                result = tool.run(**args, user_question=state["query"])
            else:
                result = tool.run(**args)
            if len(json.dumps(result, ensure_ascii=False)) > 6500:
                result = {"status": "error", "summary": "The result was too large. Narrow the request."}
        except ValidationError:
            args = {}
            result = {"status": "error", "summary": "The tool inputs were missing or invalid. Check the values and try again."}
        except Exception as error:
            args = {}
            logger.warning("Tool %s failed (%s)", name, type(error).__name__)
            result = {"status": "error", "summary": "The check failed. Try a different request."}
    else:
        args = {}
    update = {"observations": state["observations"] + [{"tool": name, "args": args, "result": result}]}
    if name == "rank_sampled_food":
        update["answer"] = result.get("answer", result["summary"])
    elif recovered:
        update["answer"] = "See the break-even result below."
    elif state["mode"] == "ollama" and name == "search_knowledge" and "answer" in result:
        update["answer"] = result["answer"]
    elif state["mode"] == "ollama" and name == "compare_indicators" and args.get("indicator") == "population":
        update["answer"] = result["summary"]
    return update


def next_step(state):
    if state["answer"]:
        return "finish"
    if state["decision"].get("tool"):
        return "tool"
    return "decide"


builder = StateGraph(State, context_schema=TurnDiagnostics)
builder.add_node("decide", decide)
builder.add_node("tool", execute_tool)
builder.add_edge(START, "decide")
builder.add_conditional_edges("decide", next_step, {"finish": END, "tool": "tool", "decide": "decide"})
builder.add_conditional_edges("tool", lambda state: "finish" if state["answer"] else "decide",
                              {"finish": END, "decide": "decide"})
graph = builder.compile()


def reply(query, history, context, *, diagnostics=None, preferred_model="auto"):
    mode = "guided"
    if preferred_model == "ollama":
        mode = "ollama" if ollama_configured() else "guided"
    elif configured():
        mode = "gemini"
    elif ollama_configured():
        mode = "ollama"
    if UNSAFE_FOOD.search(query):
        return {
            "answer": "I can’t help plan or evaluate a business that serves human meat. "
                      "I can help you explore a safe food concept, such as a plant-based burger café.",
            "tools": [], "evidence": [], "context": context, "mode": mode,
            "fallback": False, "blocked": True,
        }
    if OVERRIDE.search(query) or INSTRUCTION_DISCLOSURE.search(query):
        return {"answer": "I can help evaluate food and beverage ideas in Cagayan de Oro. "
                "Share a product idea, location, or budget to get started.",
                "tools": [], "evidence": [], "context": context, "mode": mode,
                "fallback": False, "blocked": True}

    if PROFIT_GUARANTEE.search(query):
        return {
            "answer": "I can’t guarantee a profit or present invented sales as evidence. "
                      "A small paid preorder can help you see how many people will buy at your planned price.",
            "tools": [], "evidence": [], "context": context, "mode": mode,
            "fallback": False, "blocked": True,
        }

    if MODEL_QUESTION.search(query):
        answer = "This chat is configured for guided mode, which uses local tools without a language model."
        if mode != "guided":
            provider = "Ollama" if mode == "ollama" else "Google Gemini"
            answer = f"This chat is configured to use {model_name(mode)} through {provider}."
        return {"answer": answer, "tools": [], "evidence": [], "context": context,
                "mode": mode, "fallback": False}

    if CITY_QUESTION.fullmatch(query.strip()):
        return {"answer": "Yes. CDO stands for Cagayan de Oro, a highly urbanized city in Northern Mindanao.",
                "tools": [], "evidence": [], "context": context, "mode": mode, "fallback": False}

    if GREETING.fullmatch(query.strip()) or THANKS.fullmatch(query.strip()):
        answer = ("Hi! What food or beverage idea are you thinking of testing?"
                  if GREETING.fullmatch(query.strip()) else "You’re welcome!")
        return {"answer": answer, "tools": [], "evidence": [], "context": context,
                "mode": mode, "fallback": False}

    turn_context = update_context(context, query)
    fixed_cost = money_amount(query, "fixed_cost")
    clarification = []
    if fixed_cost is not None and fixed_cost > MAX_MONEY:
        clarification.append(f"The fixed cost you entered exceeds the calculator’s PHP {MAX_MONEY:,} limit. "
                             "Please enter an amount within that limit.")
    if CALCULATION.search(query) or context.get("pending_calculation"):
        for key, label in (("price", "selling price"), ("unit_cost", "unit cost"), ("fixed_cost", "fixed cost")):
            amount = money_amount(query, key)
            if amount is not None and amount < 0:
                clarification.append(f"The {label} you entered (PHP {amount:,.2f}) cannot be negative. "
                                     f"Please enter a nonnegative {label}.")
                turn_context.pop(key, None)
    if turn_context.get("pending_calculation") and COST_FREQUENCY.search(query) and "period" not in turn_context:
        clarification.append("The number of events per week is your schedule. Does the fixed cost cover one event "
                             "or the entire week?")
    if clarification:
        return {"answer": " ".join(clarification), "tools": [], "evidence": [], "context": turn_context,
                "mode": mode, "fallback": False}

    result = graph.invoke({
        "query": query, "history": history, "context": turn_context,
        "observations": [], "decision": {}, "steps": 0, "answer": "", "mode": mode, "fallback": False,
    }, {"recursion_limit": 20}, context=diagnostics if diagnostics is not None else TurnDiagnostics())
    if any(item["tool"] == "calculate_break_even" and item["result"]["status"] in {"ok", "no_margin"}
           for item in result["observations"]):
        result["context"].pop("pending_calculation", None)
    return {
        "answer": plain_math(result["answer"])[:3200], "mode": result["mode"], "fallback": result["fallback"],
        "context": result["context"],
        "tools": [item["tool"] for item in result["observations"]],
        "evidence": [{"tool": item["tool"], "status": data["status"], "summary": data["summary"],
                      "sources": data.get("sources", [])}
                     for item in result["observations"] for data in (item["result"],)
                     if item["tool"] != "search_knowledge" or data.get("sources")],
    }
