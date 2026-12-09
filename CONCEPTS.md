# LangChain Concepts: A Simple Guide

The [README](README.md) covers setup. This guide covers the **ideas** behind the course, in plain words, with one small example each.

**One picture to hold on to:** building an agent is like **hiring an assistant**.

| Course idea | The assistant version |
|---|---|
| Model | The assistant's **brain** |
| System prompt | The **job description** |
| Tools | The **phone, computer and keys** on their desk |
| Memory | A **notebook** of past conversations |
| Context | A **name badge** saying who they're working for today |
| State | A **whiteboard** of notes for the current task |
| Middleware | **Office rules** that apply to every step |
| Human-in-the-loop | "**Get my signature** before you send anything" |

Every section below adds one thing to this assistant.

---

## The one big idea: an agent is a model in a loop

A **model** answers once. An **agent** keeps going: it thinks, uses a tool if it needs one, reads the result, and thinks again until it can answer.

```mermaid
flowchart LR
    U["You ask a question"] --> M{"Model thinks:<br/>do I need a tool?"}
    M -- "yes" --> T["Run the tool<br/>(search, calculator, database...)"]
    T -- "result" --> M
    M -- "no, I can answer" --> A["Final answer"]
```

Everything else in the course either **gives the loop more ability** (tools, MCP, sub-agents, RAG) or **controls the loop** (memory, state, middleware, human approval).

---

# Module 1: Build one agent

## 1. Model vs agent
*Notebook: `1.1_foundational_models`*

- **Model** = a brain in a jar. Ask once, get one reply.
- **Agent** = the same brain with a job and a loop.

```python
model = init_chat_model("gpt-5-nano")
model.invoke("What's the capital of the Moon?")        # one reply

agent = create_agent("gpt-5-nano")
agent.invoke({"messages": [HumanMessage("What's the capital of the Moon?")]})
```

Changing providers (OpenAI, Anthropic, Google) is just a different model name. The rest of the code stays the same.

## 2. Messages: a conversation is a list
A chat is a list of labelled messages, like a chat log:

| Message | Who said it |
|---|---|
| `SystemMessage` | The rules (system prompt) |
| `HumanMessage` | You |
| `AIMessage` | The model |
| `ToolMessage` | A tool's result |

The agent returns the whole list. **`response["messages"][-1]`** (the last message) is the final answer.

## 3. Prompting and structured output
*Notebook: `1.1_prompting`*

Prompting is **briefing a new employee**:

- **System prompt** = the job description: *"You are a sci-fi writer."*
- **Few-shot examples** = samples of good work: *"Mars → Marsialis, Venus → Venusovia."* The model copies the pattern.
- **Structured output** = a **form** the answer must fill in. You get a Python object, not free text.

```python
class CapitalInfo(BaseModel):
    name: str
    vibe: str

agent = create_agent("gpt-5-nano", response_format=CapitalInfo)
response["structured_response"].name   # → "Lunaris Prime"
```

## 4. Tools: give the brain hands
*Notebooks: `1.2_tools`, `1.2_web_search`*

The model is a smart person locked in a room. A **tool** is the phone on the desk. They can't leave the room, but they can ask for a call to be made and hear the answer.

```python
@tool
def square_root(x: float) -> float:
    """Calculate the square root of a number"""   # ← the model reads this to decide when to use it
    return x ** 0.5
```

```mermaid
sequenceDiagram
    participant You
    participant Agent as Agent (model)
    participant Tool as square_root tool
    You->>Agent: What is √467?
    Agent->>Tool: tool_call: square_root(x=467)
    Tool-->>Agent: 21.61
    Agent-->>You: √467 is about 21.61
```

**Web search** is just another tool. The model's knowledge is a **printed encyclopedia**, frozen on the day it was printed; a search tool is the **morning newspaper**.

## 5. Memory: from goldfish to notebook
*Notebook: `1.3_memory`*

By default an agent is a **goldfish**: each call is a first meeting. A **checkpointer** is a notebook it writes in after every turn. The **`thread_id`** says which page to open.

```python
agent = create_agent("gpt-5-nano", checkpointer=InMemorySaver())
config = {"configurable": {"thread_id": "1"}}

agent.invoke({"messages": [HumanMessage("My favourite colour is green")]}, config)
agent.invoke({"messages": [HumanMessage("What's my favourite colour?")]}, config)  # → green
```

```mermaid
flowchart LR
    C1["Call 1<br/>thread 1"] --> N1[("Notebook page: thread 1")]
    N1 --> C2["Call 2<br/>thread 1 → remembers"]
    C3["Call 3<br/>thread 2 → fresh start"] --> N2[("Notebook page: thread 2")]
```

## 6. Multimodal: more than text
*Notebook: `1.4_multimodal_messages`*

A message is an **envelope**. It can hold a letter (text), a photo (image) or a voice note (audio). Each item carries a label (`type`). Files travel as **base64**, which turns bytes into text.

```python
HumanMessage(content=[
    {"type": "text",  "text": "Tell me about this cat"},
    {"type": "image", "base64": img_b64, "mime_type": "image/png"},
])
```

## 7. Streaming
Instead of waiting for the full reply, `agent.stream(...)` hands you the answer **word by word**, like watching someone type.

**Module 1 lab, `1.5_personal_chef`:** model + web-search tool + system prompt + memory = a chef that suggests recipes from your leftovers and remembers the chat.

---

# Module 2: Connect the agent to the world

## 8. MCP: a universal plug for tools
*Notebooks: `2.1_mcp`, `2.1_travel_agent`*

Writing every tool yourself is slow. **MCP (Model Context Protocol)** is like **USB-C for AI tools**. Anyone builds a "device" (an **MCP server**), and any agent with the plug (an **MCP client**) can use it.

```mermaid
flowchart LR
    A["Your agent"] --> C["MCP client<br/>(MultiServerMCPClient)"]
    C -- "stdio<br/>(runs on your computer)" --> S1["Your server<br/>2.1_mcp_server.py"]
    C -- "streamable_http<br/>(over the internet)" --> S2["Kiwi.com<br/>flight search"]
    S1 --> X1["tools · resources · prompts"]
    S2 --> X2["flight tools"]
```

A server can offer three things: **tools** (things to *do*), **resources** (data to *read*) and **prompts** (ready-made *instructions*). MCP tools are async, so call the agent with **`await agent.ainvoke(...)`**.

## 9. Context vs state: the badge and the whiteboard
*Notebooks: `2.2_runtime_context`, `2.2_state`*

These two are easy to mix up:

| | **Context** (name badge) | **State** (whiteboard) |
|---|---|---|
| What | Facts about this run: user ID, settings, keys | Working notes that change as the agent works |
| Who changes it | Only you, when you call `invoke` | Tools, during the run |
| Lasts | One call | The whole thread (with a checkpointer) |
| Read in a tool | `runtime.context.x` | `runtime.state["x"]` |
| Write in a tool | Can't | `return Command(update={"x": ...})` |

```mermaid
flowchart TB
    subgraph Run["One agent run"]
        direction LR
        Badge["Context (badge)<br/>favourite_colour = blue<br/>read-only"] -. "read" .-> Tool["Tool<br/>(gets runtime: ToolRuntime)"]
        Board["State (whiteboard)<br/>messages + favourite_colour"] <-->|"read / write"| Tool
    end
    You["You: invoke(..., context=...)"] --> Badge
```

`ToolRuntime` is a **hidden argument**: LangChain fills it in and the model never sees it. That's how a tool reaches the badge and the whiteboard.

One rule to remember: when a tool returns a `Command`, it must also add a `ToolMessage` reply. Every tool call needs an answer message.

## 10. Multi-agent: a manager and specialists
*Notebooks: `2.3_multi_agent`, `2.4_wedding_planners`*

One agent with 20 tools gets confused. Instead, use a **manager** who hands each job to a **specialist**. The trick is to wrap each specialist agent **as a tool**.

```python
@tool
def search_venues(...) -> str:
    """Venue agent finds the best venue."""
    response = venue_agent.invoke({...})
    return response["messages"][-1].content   # only the result, not the working notes
```

```mermaid
flowchart TB
    User["You: wedding in Paris,<br/>100 guests, jazz"] --> Boss["Coordinator agent<br/>(the manager)"]
    Boss -- "tool call" --> F["Travel agent<br/>(MCP flights)"]
    Boss -- "tool call" --> V["Venue agent<br/>(web search)"]
    Boss -- "tool call" --> P["Playlist agent<br/>(SQL database)"]
    F -- "answer" --> Boss
    V -- "answer" --> Boss
    P -- "answer" --> Boss
    Boss --> Plan["One combined wedding plan"]
```

Why it works: each specialist has a **short prompt and few tools**, so it makes fewer mistakes, and the manager's history stays clean.

## 11. RAG: open-book exam
*Notebook: `bonus_rag`*

The model never read your company handbook. **RAG (Retrieval-Augmented Generation)** turns a closed-book exam into an **open-book** one: find the right page first, then answer from it.

```mermaid
flowchart LR
    subgraph Prepare["Prepare once (build the library)"]
        direction LR
        L["Load PDF"] --> S["Split into chunks"] --> E["Embed<br/>(text → numbers)"] --> DB[("Vector store")]
    end
    subgraph Ask["Every question"]
        direction LR
        Q["Question"] --> R["Find chunks closest<br/>in meaning"] --> G["Model answers<br/>from those chunks"]
    end
    DB --> R
```

**Embeddings** are like map coordinates for meaning: "vacation days" and "paid time off" land close together even though the words differ.

## 12. SQL agent: ask a database in plain English
*Notebook: `bonus_sql`*

A **translator** between you and the database. You ask *"Most popular artist starting with S?"*; the agent writes SQL, runs it with a tool, reads the result and answers. If the SQL fails, the error goes back to the model as text so it can fix the query and try again. **Return errors, don't crash.**

---

# Module 3: Make it production-ready

## 13. Middleware: office rules for every step
*Used in all of Module 3*

Middleware is a **checkpoint on a road**. Every request passes it, and the checkpoint can inspect it, change it or stop it. You add rules with `middleware=[...]`.

```mermaid
flowchart LR
    Start(["invoke"]) --> BA["before_agent<br/>(once per call)"]
    BA --> WM["wrap_model_call<br/>(change model / prompt / tools)"]
    WM --> M["Model"]
    M --> Q{"Tool call?"}
    Q -- "yes" --> HITL["Human approval?<br/>(HITL middleware)"]
    HITL --> T["Tool"]
    T --> WM
    Q -- "no" --> Done(["answer"])
```

| Decorator | Runs | Used for |
|---|---|---|
| `@before_agent` | Once, at the start of each call | Trimming old messages |
| `@wrap_model_call` | Around **every** model call | Picking the model or tools |
| `@dynamic_prompt` | Before every model call | Writing the system prompt |

## 14. Managing messages: lighten the backpack
*Notebook: `3.2_managing_messages`*

The history is a **backpack** carried into every model call. Long chats make it heavy: slower, more expensive, and eventually too big for the model (its *context window*).

- **Summarize** (`SummarizationMiddleware`): swap a stack of old pages for **one summary page**.
- **Trim / delete** (`@before_agent` + `RemoveMessage`): **throw out** pages you don't need, such as old tool output.

## 15. Human-in-the-loop: "get my signature first"
*Notebook: `3.3_hitl`*

Like an intern: reading mail is fine on their own, sending mail needs your OK.

```python
HumanInTheLoopMiddleware(interrupt_on={"read_email": False, "send_email": True})
```

```mermaid
sequenceDiagram
    participant You
    participant Agent
    participant Tool as send_email
    You->>Agent: Reply to my email
    Agent-->>You: ⏸ __interrupt__: "I want to send this. OK?"
    Note over Agent: paused and saved by the checkpointer
    You->>Agent: Command(resume = approve / reject / edit)
    Agent->>Tool: send (approve or edit)
    Agent-->>You: Done (or a new draft, after reject)
```

- **approve**: send it as written
- **reject**: don't send, and explain why. The agent rewrites it.
- **edit**: send with your changes

Pausing needs a **checkpointer** so the paused run can be found again by its `thread_id`.

## 16. Dynamic agents: change on every call
*Notebooks: `3.4_dynamic_models`, `3.4_dynamic_prompts`, `3.4_dynamic_tools`*

Same agent, adjusted per request by middleware:

| What changes | Metaphor | Example from the course |
|---|---|---|
| **Model** | Small car for short trips, van for long ones | Over 10 messages → switch to a bigger model |
| **Prompt** | One receptionist, a script per visitor | `user_language="Irish"` → "only respond in Irish" |
| **Tools** | Key cards: staff open every door, visitors only the lobby | `external` users can't see the `sql_query` tool |

All three use the same move: **look at the request → `request.override(...)` → `handler(request)`**.

## 17. Everything together: the email agent
*Notebook: `3.5_email_agent`*

A **bank front desk**:

```mermaid
flowchart LR
    S(["Start<br/>authenticated = empty"]) --> A["Only tool: authenticate<br/>prompt: 'authenticate users'"]
    A -- "email + password match<br/>the context" --> W["State: authenticated = True"]
    W --> B["Tools: check_inbox, send_email<br/>prompt: 'check inbox and send emails'"]
    B -- "send_email" --> H{"Human approves?"}
    H -- "approve" --> Sent(["Email sent"])
    H -- "reject" --> B
```

Context (the correct login) + state (`authenticated`) + dynamic tools + dynamic prompt + human-in-the-loop, all in one agent. The `.py` version runs the same agent as a server with `langgraph dev`. To see how it becomes a chat app in the browser, read [notebooks/module-3/AGENT_UI_GUIDE.md](notebooks/module-3/AGENT_UI_GUIDE.md).

---

# The big map: how it all connects

```mermaid
flowchart TB
    subgraph M1["Module 1: one agent"]
        Model["Model<br/>(the brain)"]
        Prompt["System prompt<br/>+ structured output"]
        Tools["Tools<br/>(@tool, web search)"]
        Memory["Memory<br/>(checkpointer + thread_id)"]
        Multi["Multimodal messages"]
    end

    Agent(("AGENT<br/>= model in a loop"))

    subgraph M2["Module 2: connect to the world"]
        MCP["MCP<br/>(plug-in tools)"]
        Context["Context<br/>(badge, read-only)"]
        State["State<br/>(whiteboard, read/write)"]
        Sub["Sub-agents<br/>(agent as a tool)"]
        RAG["RAG<br/>(search your documents)"]
        SQL["SQL agent<br/>(ask a database)"]
    end

    subgraph M3["Module 3: control and production"]
        MW["Middleware<br/>(rules on every step)"]
        Sum["Summarize / trim<br/>messages"]
        HITL["Human-in-the-loop<br/>(approve / reject / edit)"]
        Dyn["Dynamic model,<br/>prompt and tools"]
    end

    Model --> Agent
    Prompt --> Agent
    Tools --> Agent
    Multi --> Agent
    Memory --> Agent

    MCP -- "supplies" --> Tools
    RAG -- "is a" --> Tools
    SQL -- "is a" --> Tools
    Sub -- "wrapped as" --> Tools
    Context -- "read by tools via ToolRuntime" --> Tools
    State -- "read and written by tools" --> Tools
    Memory -- "saves" --> State

    MW -- "wraps" --> Agent
    Sum -- "is a" --> MW
    HITL -- "is a" --> MW
    Dyn -- "is a" --> MW
    Context -- "drives" --> Dyn
    State -- "drives" --> Dyn
    Memory -- "needed to pause/resume" --> HITL
```

**Read it like this:** Module 1 builds the agent. Module 2 gives it more **tools** (MCP, RAG, SQL, other agents) and more **information** (context and state). Module 3 wraps it in **middleware**, the rules that decide which model, prompt and tools it gets, keep its memory short, and ask a human before risky actions.

---

## Quick lookup: "I want my agent to…"

| I want to… | Use | Notebook |
|---|---|---|
| Answer in a fixed shape | `response_format=` | 1.1_prompting |
| Do things (calculate, search) | `@tool` | 1.2 |
| Remember the conversation | `checkpointer=` + `thread_id` | 1.3 |
| Understand images or audio | content blocks | 1.4 |
| Use someone else's tools | MCP client | 2.1 |
| Know who the user is | `context_schema=` + `context=` | 2.2_runtime_context |
| Save facts during a chat | `state_schema=` + `Command(update=)` | 2.2_state |
| Split a big job across agents | agent as a tool | 2.3, 2.4 |
| Answer from my documents | RAG | bonus_rag |
| Answer from a database | SQL tool | bonus_sql |
| Keep long chats cheap | `SummarizationMiddleware` / `RemoveMessage` | 3.2 |
| Ask me before acting | `HumanInTheLoopMiddleware` | 3.3 |
| Change model, prompt or tools per request | `@wrap_model_call`, `@dynamic_prompt` | 3.4 |
