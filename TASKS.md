# DS314 SDG 8 chatbot tasks

The assignment brief lists **December 19, 2026** as the submission and presentation date. The project is for two students. Sources and the official starter are linked in [AGENTS.md](AGENTS.md).

## Working proposal

Build a Philippine first-time jobseeker assistant that helps students and recent graduates prepare to apply, find documented training options, and estimate routine work costs. Use a practical, supportive tone. Treat the audience, location, brand, and feature choices below as provisional. Record the team’s decisions in Task 1. The chatbot should keep employment guidance informational, use no personal identifiers, and avoid promising placement, eligibility, or availability.

## Build and verify

| Task | Work and completion criteria | Rubric |
| --- | --- | --- |
| [ ] 1. Define the project | Record the chatbot name, target audience, problem, SDG 8 connection, scope, and example conversations. Assign partners and identify official data sources to verify. | Use case and identity · 10% |
| [ ] 2. Set up the official starter | Copy the starter into this folder, preserve these planning files, and confirm the local browser and API run. Use a supported Python environment and configure Gemini through a local environment variable. Record the starter baseline and planned customizations. | Foundation for implementation and setup |
| [ ] 3. Build the knowledge base and RAG | Collect relevant, permitted sources. Record organization, title, URL, and date when available. Clean and chunk the content, preserve source and page or section metadata, and return a small set of relevant passages. Demonstrate a grounded answer with traceable sources and a no-match response. Label any synthetic content. | RAG and knowledge base · 20% |
| [ ] 4. Build three domain tools | Proposed tools are a training resource finder over a curated catalog, an application checklist generator with clearly distinguished suggested and verified requirements, and a work-cost calculator using user-provided amounts and frequency. Give each a typed schema, clear response, and validation for missing or invalid input. Show the chatbot selecting and calling each one. Register RAG retrieval as its own action. | Tool calling · 20% |
| [ ] 5. Wire routing and memory | Use the starter’s controller, LangGraph workflow, and browser-session memory. Verify direct answers, retrieval, tool use, clarification, and graceful stops. Show a natural follow-up carrying over a relevant preference, then show that a new chat resets it. Verify session isolation. | Memory, workflow, and agentic behavior · 15% |
| [ ] 6. Implement the prompt and guardrails | Set role, audience, voice, scope, source-use rules, tool instructions, and limitations. Check a benign request, unrelated request, override attempt, missing evidence, invalid tool inputs, and a tool failure. Acknowledge uncertainty and direct professional or official questions to appropriate channels. | System prompt and guardrails · 10% |
| [ ] 7. Customize the starter UI | Add the chosen name, scope, tone, and representative prompts. Make sources, errors, and new-conversation controls easy to use. Run desktop and narrow-screen smoke checks. Capture interface screenshots for the report. | UI and visual branding · 5% |
| [ ] 8. Test and rehearse | Run the demonstration checklist below through the normal app. Capture expected and actual results, including any inconsistent behavior. Rehearse the deployed flow with both partners. | Testing, demonstration, and explanation · 10% |
| [ ] 9. Write the README and report | Document setup, Python dependencies, required environment variables, run commands, use case, and known limitations. Complete the report outline below with a diagram, screenshots, real test evidence, references, and both partners’ contributions. | Documentation and setup · 10% |
| [ ] 10. Publish and submit | Publish the app at the root of the team’s GitHub repository, deploy it to Render, configure credentials in Render, and verify accessible links and working model responses. Submit GitHub link, public Render link, and the report. | Required submission |

For an initial split, one partner can own the corpus and RAG while the other owns tools and workflow. Share the prompt, guardrails, integration tests, report, and demo. Record the work each partner actually performs.

## Demonstration checklist

For each case, record the input, expected behavior, actual result, and a screenshot or transcript excerpt when useful.

- [ ] Grounded question with a relevant citation.
- [ ] Each of the three tools selected and executed from chat, with a correct result.
- [ ] Relevant earlier context carried into a later turn, plus reset and session isolation checks.
- [ ] Intent routing demonstrated across a direct answer, a knowledge question, and a tool request.
- [ ] Out-of-scope request and instruction override handled appropriately. A related legitimate request still works.
- [ ] Insufficient knowledge, invalid input, and a tool failure handled without an invented answer or result.
- [ ] Public Render deployment opens and supports the planned demonstration.

## Report outline

1. Project overview and SDG 8 alignment
2. Chatbot design and branding with interface screenshots
3. System architecture and workflow with a diagram
4. Knowledge base and RAG with data provenance and preparation
5. Tool calling and agentic behavior with a sample interaction per tool
6. Memory with retention details and a sample conversation
7. System prompt and guardrails
8. Starter customizations and both partners’ contributions
9. Testing and results with input, expected behavior, and actual result
10. Limitations and recommendations
11. References, with any synthetic data clearly labeled
