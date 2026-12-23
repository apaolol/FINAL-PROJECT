"""Rank curated passages with a small lexical index, as in Choox's local mode."""

import re

from tools.evidence import SOURCES, load, terms

STOP = set("a an and about are can cdo cagayan de oro city does how i in is it local of the to tell me what where which with would you".split())
GENERIC = set("also any business do find give information more provide some type use using".split())
PASSAGES = [(row, terms(row["tags"]) - STOP, terms(row["text"]) - STOP)
            for row in load("passages.json")]
WASTE_TOPIC = re.compile(r"\b(?:waste(?:water)?|garbage|trash|rubbish|recycl\w*|compost\w*|food scraps|refuse collection|grease disposal|basura)\b", re.I)


def licensing_question(query):
    return bool(re.search(r"\b(?:licen[cs](?:e[sd]?|ing)|business one[- ]stop shop)\b", query, re.I))


def search_knowledge(query, *, user_question=None):
    if licensing_question(query):
        plan_only = bool(re.search(r"\b(?:city plan|clup|land use plan|business one[- ]stop shop)\b", query, re.I))
        source_id = "clup-one-stop" if plan_only else "cdo-charter-permits"
        passage = next((row for row, _, _ in PASSAGES if row["source"] == source_id), None)
        exact_detail = re.search(r"\b(?:fees?|cost|requirements?|documents?|deadline|how long|how much)\b", query, re.I)
        if not passage or exact_detail:
            answer = ("I couldn't verify that licensing detail in the sources I have. "
                      "Check with Cagayan de Oro’s Business Permits and Licensing Division for the current details.")
            return {"status": "no_match", "summary": answer, "answer": answer, "sources": [SOURCES[source_id]]}
        answer = passage["text"]
        return {"status": "ok", "summary": answer, "answer": answer, "sources": [SOURCES[source_id]]}

    query_terms = terms(query) - STOP - GENERIC
    waste_requested = WASTE_TOPIC.search(query if user_question is None else user_question)
    scored = [(2 * len(query_terms & tags) + len(query_terms & words), index, row)
              for index, (row, tags, words) in enumerate(PASSAGES)
              if waste_requested or row["source"] != "clup-commercial-waste"
              if query_terms & tags or len(query_terms & words) >= 2]
    hits = [row for score, _, row in sorted(scored, key=lambda item: (-item[0], item[1])) if score >= 2][:2]
    if not hits:
        return {"status": "no_match", "summary": (
            "The local source collection did not have a passage that answered this. "
            "It covers census figures, city economic indicators, and historic business permits."
        )}
    return {
        "status": "ok",
        "summary": "\n\n".join(row["text"] for row in hits),
        "sources": [SOURCES[row["source"]] for row in hits],
    }
