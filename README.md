# askier

> For now the interface and the test script are in Polish. The people, phone numbers and addresses in the app are
> made-up test data.

askier (short for *asystent kierownika produkcji*, Polish for "production manager's assistant") helps a film
production manager prepare a shoot. It reads a script scene by scene and builds what a production office needs:
who is in each scene, what has to be on set, when it can be shot and an estimate of the budget. LLM agents read
the script, support the schedule and answer questions. Wherever a rule is enough, plain code does the work:
splitting the script, reading scene headings, checking the schedule, filling document templates, adding up costs.
A person reviews the results, corrects them and makes the decisions.

![Starting a project: title, shooting dates and the script as a PDF or text file](screenshots/new-project.jpg)

## What happens to a script

Code splits the script into scenes and reads place, interior/exterior and time of day from each heading. Then three
agents (characters, props and costumes, location details) go through every scene. Each finding has to come with a
word-for-word quote, and code looks for that quote in the scene. Scene 5 below gets 15 findings, each one
underlined where it was found.

![Scene 5 of "Dekalog I": every underlined word is a finding, and each finding in the margin points to the quote it came from](screenshots/scene-quotes.jpg)

<sub>Excerpts from "Dekalog I" by Krzysztof Kieślowski and Krzysztof Piesiewicz.</sub>

The analysis is only half of the data. The rest comes from people, through forms: actors and crew with their free
days and daily rates, locations with addresses and costs, the equipment list. askier joins the two, and any result
of the analysis can be corrected by hand. A new analysis never overwrites a corrected field.

## Schedule and chat

A graph in Neo4j knows on which days each actor and location is free. A reasoning model proposes the shooting days,
and code checks the proposal against hard rules, for example at most three script pages a day. If a rule is
broken, code tells the model which one and asks for a corrected plan. After three unsuccessful tries code builds
the plan by itself. A change to an accepted plan waits until a person accepts it. For testing, the scheduler
currently works on up to eight scenes at a time.

![The schedule: the film graph shows on which days each scene can be shot, the model proposes the days, code checks them](screenshots/schedule.jpg)

The chat agent has ten tools over the databases, both graphs and the plan, and shows each step it takes.

![The chat window with the agent's steps: tools it called, where the data came from, and a translated summary of its reasoning](screenshots/chat-steps.jpg)

## Documents and storyboard

Code fills printable templates with data from three places: the analysis, the forms and the current plan. In the
actor's contract below, the scenes with the role come from the analysis, the shooting days from the plan, and the
contact details and the daily rate from the forms. The budget works the same way: days from the plan times the
daily rates. A person completes the rest before anything is signed.

![An actor's contract filled in by askier](screenshots/actor-contract.jpg)

For the storyboard, a model first writes a project bible that describes each character and location once, so they
look the same in every frame. Then a model splits a scene into frames, keeping only the characters the analysis
found in that scene, and code turns each frame into a plain-language prompt with the descriptions from the bible.
An image model (Gemini) draws a frame only when someone asks for it.

![Storyboard for scene 8: the lines of the scene, the drawn frame, and the prompt askier built for the image model](screenshots/storyboard.jpg)

## Data protection and the log

Phone numbers, email addresses, national ID numbers and bank account numbers are replaced with tokens before scene
text or chat reaches the model, and so are addresses taken from the database. The model answers with `[TEL-1]`;
askier puts the real number back for the person reading. Names are not masked.

askier also keeps a log of each session: what a model did, what code checked and what a person decided, with the
cost of each step.

![The project card in the AI log, computed by code from the scenes and the log](screenshots/ai-log-card.jpg)

## Numbers from one real run

All 30 scenes of "Dekalog I" with Claude Haiku: 90 model calls in about 59 seconds, about $0.09, and 371 of 372 quotes
found in the text. That says the quotes are real, not that every reading of a scene is right. I haven't measured
accuracy formally, so a person reviews the results. In 5 of the 30 scenes the cast and extras were corrected by
hand.

## What went wrong along the way

Some of these problems I fixed by changing the instructions or the workflow. Others went away on their own as
newer models arrived.

In the thesis version the script went to OpenAI models (GPT-4o mini, GPT-4o, o3-mini) in chunks cut at scene
boundaries. I tested 4,000, 7,000 and 10,000 characters: bigger chunks gave the model more context, but it lost
small details such as props, so 4,000 stayed the default. The notes from those tests show other mistakes too. In
one scene the model left the cast empty and put two named characters among the extras. It added fields nobody
asked for, slipped into English, and listed a chess set as separate pieces. Scene numbers came from the model's
memory of the conversation. Today code numbers the scenes, each scene goes to the model on its own, and every
finding needs a quote.

The schedule was the hardest part. The model kept breaking the industry rule of about three script pages per
shooting day, and it didn't plan location by location, so the crew kept going back to the same places. In three
plans I saved from spring 2025, 6 of 18, 8 of 10 and 9 of 14 days went over the limit, and in one of them the crew
returned to the same flat four times. For a while plain code built the schedule, grouping scenes by location.
Today the model proposes the plan again, but it no longer has the last word: code checks every rule, and the plan
is either corrected or built by code.

Later, the character agent left out a named character who was standing still and put a woman carrying a child
among the extras. Version 2 asks who is in the frame, not who moves. The model first lists every mention of a
person, and code holds the final list to that inventory. Results can still vary between runs.

## My part

askier grew out of my engineering thesis, defended in April 2026. I started much earlier, sending scenes to GPT-3.5
and then GPT-4 through the OpenAI API. The first working version ran on n8n workflows with later OpenAI models,
MongoDB, MySQL and a Pinecone vector index that gave the chat knowledge about film production.
For the version I defended, I moved the analysis to Claude on AWS Bedrock: in my comparisons Claude read the script
better and made fewer mistakes, though I didn't test that formally. The natural next step was to learn how agentic
systems are built in code rather than configured in the Bedrock console, because code gives far more control. So I
rebuilt askier on LangChain and LangGraph with a Neo4j graph, and it now runs in Docker containers on a Google
Cloud VM. When I applied to a film school, the school took note of my thesis and showed initial interest, so I am
also exploring askier as a tool for students of Film and TV Production Organization.

The idea, the research and the decisions are my own. I designed the data model: the scene document in MongoDB
(first in the cloud, now in a container), the MySQL tables for people, locations, shooting days and costs, and the
JSON structure that describes a scene. I also wrote the original agent instructions, refined them with several
LLMs, and Claude wrote the current versions from them. Much of the code was written with an AI assistant: since
March 2026 I have built askier mainly with Claude Code.

Python, Flask, LangChain/LangGraph, Claude, Gemini, MySQL, MongoDB, Neo4j, Docker, Google Cloud.

## If you want to look closer

- [`snippets/`](snippets) holds excerpts copied unchanged from the code:
  [one scene through one agent](snippets/scene_pipeline.py),
  [the quote check](snippets/quote_check.py),
  [cleaning up the character list](snippets/character_cleanup.py),
  [masking contact details](snippets/pii_vault.py),
  [the session log and human decisions](snippets/audit_log.py),
  [schedule rules and the retry loop](snippets/schedule_rules.py),
  [the graph query for possible days](snippets/feasible_days.cypher),
  [the guest account and spending limits](snippets/guest_and_budget.py).
- [`agent-instructions/characters.en.md`](agent-instructions/characters.en.md) is the full prompt of the character
  agent, with what code does to its answer.
- [`docs/architecture.md`](docs/architecture.md) covers the databases, deployment and the schedule loop.
