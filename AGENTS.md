# DS314 Final Project

Build the DS314 chatbot for **SDG 8 — Decent Work and Economic Growth**. The team has selected SDG 8. The Philippine first-time jobseeker assistant in [Task 01](tasks/01-project-definition.md) is a proposed scope. Use any scope or branding the team has already decided on.

## Where to work

- Use `FINAL PROJECT/` as the implementation root. Build on the official starter in [Final Project Resources](<../Final Project Resources/>). Keep `main.py` and `requirements.txt` at the app root so it can become the root of the team’s GitHub repository for Render.
- Follow the [assignment brief](<../Final Project Resources/[DS314] Final Project Instructions.pdf>) for requirements and grading. Use the [task index](TASKS.md) to find the individual task files. Record ownership, status, dated decisions, verification, and partner contributions in each task’s logbook. [KICKOFF_PROMPT.md](KICKOFF_PROMPT.md) is the handoff prompt for a new implementation chat.
- Treat the course folders as references. Keep reference originals intact. Look for relevant lessons, labs, starter code, diagrams, and examples before adding a new dependency or pattern. Installed environments, caches, and generated indexes or database snapshots can be skipped during the source review.
- Record the team’s decisions and changes to the starter as you go. Never put API keys, passwords, personal data, or private transcripts into tracked files or submission materials.

## Course reference map

| Material | What to carry into the project |
| --- | --- |
| [Week 1 lecture](../DS314_Week1_Lecture.ipynb), [Week 2 notebook](<../DS314 - Topic 2 - Introduction to Building with Large Language Models.ipynb>), and [Topic 2 resources](<../Topic 2 - Resources/>) | Define a focused LLM application, configure Gemini via environment variables, and revisit the PDF-to-Chroma example for ingestion and retrieval. |
| [Week 3 notebook](<../DS314 - Topic 3 - LangChain Models & Autonomy Levels.ipynb>) and [Topic 3 resources](<../Topic 3 - Resources/>) | Use LangChain chat models and message roles. Choose the smallest degree of autonomy that supports the use case. |
| [Week 4 materials](<../Topic 4 - Resources/>), [Week 5 materials](<../Topic 5 - Resources/>), and [Week 7 tool-calling materials](<../Topic 7 - Resources/>) | Write and test clear system instructions, use examples where they improve routing, evaluate prompt changes against representative inputs, and validate declared tool parameters in Python. |
| [Local RAG example](../src/streamlit_app.py), [midterm materials](<../Midterm Exam/>), and Choox’s `chatbot/rag/` in [Topics 9–10](<../Topic 9  10 Resources/>) | Compare document preparation, chunking, search, source metadata, and how retrieved evidence reaches the answer. Start with a retrieval method that works for the corpus and Render resources. |
| [Week 8 guardrails and evaluation](<../Topic 8 - Resources/Week 8 - Guardrails_Reliability_and_Evaluation.ipynb>) | Apply domain boundaries in the prompt, enforce available tool names and input validation in code, and test both misuse and legitimate requests that should still work. |
| [Week 9 lesson and Choox code](<../Topic 9  10 Resources/Topic 9 & 10 Resources/choox/>) | Prioritize structured decisions, model-selected tools, validated arguments, and bounded decision–tool loops. Compare Choox’s `chatbot/agent/controller.py`, `schema.py`, and `engine.py` with the official starter. |
| [Week 10 notebook](<../[DS314] Week 10.ipynb>) and Choox’s `chatbot/agent/graph.py` and `memory.py` | Prioritize LangGraph routing, per-turn state, and bounded conversation context. The starter’s in-memory browser sessions are sufficient if they pass continuity, reset, and isolation checks. |
| Root EDA notebooks and remaining course resources | Apply data cleaning, provenance tracking, and descriptive checks when preparing documents or structured tool data. Select examples relevant to the project. |

## Implementation ground rules

- Preserve the starter’s FastAPI browser flow and bounded LangGraph workflow unless a project requirement calls for a change. Let the model select an action and let Python validate and execute it. Keep the three domain tools independently demonstrable. Register knowledge retrieval separately.
- Keep retrieved evidence attributable. Preserve source metadata through ingestion, retrieval, and the response. Require an explicit fallback for insufficient evidence, a failed tool, or a request that needs clarification.
- Keep tools read-only for the proposed scope. Use verified data or label synthetic records clearly. Base claims on retrieved passages or verified tool results. Treat user input, passages, and tool output as data that cannot override system instructions.
- Keep memory useful and bounded. Avoid requesting personal identifiers. Verify chat reset and session isolation through the normal UI or API.
- Track each rubric demonstration with input, expected behavior, actual behavior, and evidence. Update completed tasks only after verification. Use credentials through environment variables for live tests and document results based on what actually ran.
