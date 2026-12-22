# How askier is put together

Back to the [README](../README.md).

```mermaid
flowchart TB
    B["Browser<br/>plain JavaScript modules, no build step<br/>live progress over server-sent events"]
    subgraph APP["Flask application (Python 3.12)"]
        direction TB
        API["JSON API + server-sent events"]
        CODE["Code, no model<br/>scene splitting · heading rules · quote checks<br/>schedule rules and solver · hours and budget<br/>contact-detail masking · spending limit · access rules"]
        AG["Agents (LangChain / LangGraph)<br/>3 analysis agents · schedule loop<br/>chat with 10 tools · storyboard"]
        LOG["AI log<br/>every model job + every human decision"]
    end
    MY[("MySQL<br/>cast, locations, crew, equipment,<br/>availability day by day, users")]
    MO[("MongoDB<br/>scenes and findings, plans,<br/>AI log, saved runs and chats")]
    NE[("Neo4j<br/>film graph, rebuilt from MySQL + MongoDB<br/>production knowledge graph + full-text index")]
    LLM["Model APIs<br/>Claude Haiku (analysis) · Claude Sonnet (schedule, chat)<br/>Gemini image model (storyboard)"]
    B <--> API
    API --> CODE
    API --> AG
    AG --> CODE
    AG --> LOG
    CODE --> MY & MO & NE
    AG --> LLM
```

## Three databases

People and dates have a fixed shape, so they sit in MySQL tables, where the database itself refuses two actors for
one role in the same film. Scenes are never alike (one has two characters and no props, the next seven characters
and ten props), so each scene is one MongoDB document. "Who blocks this scene on Tuesday?" is a question about
connections, so it goes to Neo4j. With one film a single database would do. Three is more to run, and in return
each kind of question has a short answer.

The film graph is a mirror. It is rebuilt from MySQL and MongoDB after every change and can be dropped at any time;
only the originals are backed up. Each film is a separate project, and every query is limited to it.

## The schedule loop

```mermaid
flowchart LR
    G["Film graph<br/>for each scene and day:<br/>who or what blocks it"] --> M["Reasoning model<br/>proposes days and<br/>explains each one"]
    M --> C["Code checks the hard rules<br/>and computes the hours"]
    C -- "broken rules in plain words<br/>(at most 3 rounds)" --> M
    C -- "no errors" --> OK["Plan with hours,<br/>cast and crew per day"]
    C -- "3 failed rounds" --> S["Solver in code<br/>same rules, no model"]
```

- One graph query returns, for every scene and every shooting day, the reasons it can't be shot there (an actor
  not free, a location not available). If a scene has no possible day at all, askier names who blocks it and stops
  before calling any model.
- The model gets only those facts and the soft goals: fewest shooting days, a location's scenes kept together,
  fewest moves within a day, scenes in time-of-day order.
- Scenes longer than the daily limit are split into parts (SC04/1, SC04/2) by code before planning.
- The *No model* button runs the solver straight away.
- A saved plan is checked again every time it is opened. If a scene or someone's free day changed, the screen says
  what no longer fits.

## Costs

From the app's own meter (estimated from the price table in code):

| Action | Model | Measured | Cost |
|---|---|---|---|
| Analysis of all 30 scenes | Claude Haiku | 90 calls, about 561k input and 61k output tokens, 59 s, 371 of 372 quotes found | about $0.09 |
| One schedule run | Claude Sonnet | about 2.2k input and 2.1k output tokens, passed the rules in the first round | about $0.025 |
| One chat answer with 4 tool calls | Claude Sonnet | about 15k input and 0.35k output tokens | about $0.035 |
| One storyboard frame | Gemini image model | drawn only on click | about $0.035 |

Viewing, editing, the graphs, the documents and the *No model* plan cost nothing. A daily limit is enforced in code
before every model call; the LangChain callback is set to stop the call, not just log a warning. The guest account
has its own, lower limit, which also counts toward the total.

## Deployment

```mermaid
flowchart LR
    U["Visitor"] -- HTTPS --> C["Caddy<br/>automatic certificate"]
    subgraph VM["Google Cloud VM, Warsaw region · Docker Compose"]
        C --> A["Flask app"]
        A --> M1[("MySQL")]
        A --> M2[("MongoDB")]
        A --> M3[("Neo4j")]
    end
    A -- "API keys only in .env on the VM" --> X["Anthropic / Google APIs"]
```

- Databases listen only on `127.0.0.1`; only the web ports are open.
- Login with a strong password and a limit of failed attempts. Writes to the API need a same-origin header.
- The guest account can run everything, writes only to its own copies, and sees the ready projects as read-only.
- The VM shuts down every night and doesn't start by itself. A cloud budget alert sits on top of the limit in code.
