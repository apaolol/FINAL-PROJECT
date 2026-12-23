"""Use model tool decisions or the guided controller."""

import json
import os
import re
from dataclasses import dataclass
from functools import lru_cache

from langchain_google_genai import ChatGoogleGenerativeAI

from agent.guided import CDO, areas_in, guided_decision, requested_indicator
from agent.prompt import SYSTEM_PROMPT
from tools.registry import TOOLS
from tools.retrieval import licensing_question


@dataclass
class ModelUsage:
    calls: int = 0
    counted_calls: int = 0
    input_tokens: int = 0
    output_tokens: int = 0


def configured():
    return bool(os.getenv("GEMINI_API_KEY", "").strip())


def ollama_configured():
    return bool(os.getenv("OLLAMA_MODEL", "").strip())


def model_name(mode):
    if mode == "ollama":
        return os.environ["OLLAMA_MODEL"].strip()
    return os.getenv("GEMINI_MODEL", "gemini-3.1-flash-lite")


@lru_cache(maxsize=1)
def model():
    llm = ChatGoogleGenerativeAI(
        model=model_name("gemini"),
        api_key=os.environ["GEMINI_API_KEY"],
        max_retries=0,
        timeout=12,
        max_output_tokens=850,
    )
    return llm.bind_tools([tool.declaration(name) for name, tool in TOOLS.items()])


@lru_cache(maxsize=1)
def ollama_model(name):
    from langchain_ollama import ChatOllama

    llm = ChatOllama(
        model=name,
        base_url="http://127.0.0.1:11434",
        client_kwargs={"timeout": 20},
        temperature=0,
        num_predict=850,
    )
    return llm.bind_tools([tool.declaration(tool_name) for tool_name, tool in TOOLS.items()])


def choose(state, usage):
    query = state["query"].casefold()
    if re.search(
        r"\b(?:food|drink|beverage|menu|restaurant) (?:business )?ideas\b",
        query,
    ) and re.search(r"\b(?:good|suggest|recommend|give|brainstorm|pursue)\b", query):
        return {"answer": (
            "Here are three food ideas you could test in Cagayan de Oro:\n\n"
            "- **Chicken rice bowls** with two sauces and one price. Take lunch preorders to see which version sells.\n"
            "- **Mini croffles** in a small sampler box. Test two flavors through paid weekend preorders.\n"
            "- **Iced calamansi tea** in one size. Test a small batch at a pop-up and track cups sold and cost per cup.\n\n"
            "These are pilot ideas. Which barangay and starting budget are you considering?"
        )}
    if (re.search(r"\b(?:dominant|common(?:est)?|frequent(?:ly)?|most served|most listed)\b", query)
            and re.search(r"\b(?:food|dishes?|cuisines?|menus?|restaurants?)\b", query)
            and not re.search(r"\b(?:orders?|ordered|sales|sold|permits?|revenue|jobs|employment)\b", query)):
        areas = areas_in(query)
        if len(areas) > 1:
            return {"answer": "Which area should I check in the sampled menus?"}
        return {"tool": "rank_sampled_food", "args": {"area": areas[0] if areas else CDO}}

    if state["mode"] == "guided":
        return guided_decision(state)

    using_ollama = state["mode"] == "ollama"
    if using_ollama:
        previous_reply = next((message for message in reversed(state["history"])
                               if message["role"] == "assistant"), {})

    if using_ollama and not state["observations"]:
        evidence = previous_reply.get("evidence", [])
        if (re.fullmatch(r"(?:yes(?:[,\s]+please)?|sure|please do|go ahead)[.!]?", query.strip())
                and len(evidence) == 1 and evidence[0]["tool"] == "calculate_break_even"):
            if evidence[0]["status"] == "no_margin":
                return {"answer": "To reach break-even, the selling price needs to exceed the variable cost "
                                  "per order. Would you like to try a higher selling price or a lower "
                                  "variable cost? Give me a new amount and I’ll recalculate."}
            if evidence[0]["status"] == "ok":
                return {"answer": "We can compare another break-even scenario. Which would you like to change: "
                                  "the selling price, variable cost per order, or fixed costs? "
                                  "Give me a new amount and I’ll recalculate."}

        areas = areas_in(query)
        if areas and requested_indicator(query)[0] == "population" and not re.search(
            r"\b(?:growth|density|projection|projected|forecast)\b", query
        ):
            years = list(dict.fromkeys(int(year) for year in re.findall(r"\b20\d{2}\b", query)))
            return {"tool": "compare_indicators", "args": {
                "indicator": "population", "areas": areas, "years": years,
            }}
        if licensing_question(query):
            return {"tool": "search_knowledge", "args": {"query": state["query"]}}

    data = {key: state[key] for key in ("query", "context", "observations")}
    data["history"] = [message for message in state["history"] if message["role"] == "user"]
    prompt = SYSTEM_PROMPT
    if using_ollama:
        # Prior replies and evidence are conversation data, separate from current tool observations.
        # Past results are useful for genuine follow-ups, but can distract the model
        # when the user asks a new, self-contained question.
        follows_up = bool(re.search(
            r"^(?:yes\b|no\b|sure\b|switch\b|remind\b|what if\b|why\b|recalculate\b)"
            r"|\b(?:previous|earlier|that result|the calculator|our plan)\b", query,
        ))
        previous_evidence = previous_reply.get("evidence", []) if follows_up else []
        if follows_up and not previous_evidence:
            previous_evidence = next((message["evidence"] for message in reversed(state["history"])
                                      if message["role"] == "assistant" and message.get("evidence")), [])
        data["previous_reply"] = previous_reply.get("content", "") if follows_up else ""
        data["previous_tool_results"] = [
            {"tool": item["tool"], "status": item["status"], "summary": item["summary"][:1200]}
            for item in previous_evidence
        ]
        prompt += ("\nUse the previous reply to interpret short follow-ups. Refer to previous tool results "
                   "only when relevant to the current question. If the next step is ambiguous, "
                   "ask a focused question.")
        if state["observations"]:
            prompt += ("\nUse the observations to answer the question directly. "
                       "Call a different tool only if it resolves a separate part of the request.")
    llm = ollama_model(model_name("ollama")) if using_ollama else model()
    usage.calls += 1
    response = llm.invoke([("system", prompt), ("human", json.dumps(data, ensure_ascii=False))])
    if response.usage_metadata is not None:
        usage.counted_calls += 1
        usage.input_tokens += response.usage_metadata["input_tokens"]
        usage.output_tokens += response.usage_metadata["output_tokens"]
    if using_ollama and response.invalid_tool_calls:
        raise ValueError("Ollama returned an invalid tool call")
    if response.tool_calls:
        call = response.tool_calls[0]
        return {"tool": call["name"], "args": call["args"]}
    if response.invalid_tool_calls:
        return {"answer": "I couldn't read the tool request. Please rephrase your question."}
    content = response.content
    if isinstance(content, list):
        content = "\n".join(block["text"] for block in content
                            if isinstance(block, dict) and block.get("type") == "text"
                            and isinstance(block.get("text"), str))
    content = str(content or "").strip()
    # Qwen2.5-Coder can emit its tool request as a standalone JSON object.
    if using_ollama and content.startswith("{"):
        try:
            call = json.loads(content)
        except ValueError:
            call = None
        if isinstance(call, dict) and "name" in call and "arguments" in call:
            name, args = call["name"], call["arguments"]
            if not isinstance(name, str) or name not in TOOLS or not isinstance(args, dict):
                raise ValueError("Ollama returned an invalid tool call")
            return {"tool": name, "args": args}
    return {"answer": content or "Could you clarify the product, area, or inputs?"}
