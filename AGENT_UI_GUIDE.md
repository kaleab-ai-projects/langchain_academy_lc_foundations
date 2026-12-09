# From Notebook to Chat App: How the Email Agent Shows Up in a UI

You run one command, open a link, and your [`3.5_email_agent.py`](notebooks/module-3/3.5_email_agent.py) is suddenly a chat app in the browser. This guide explains what is going on: high level first, details after.

> All files mentioned live in [`notebooks/module-3/`](notebooks/module-3/) unless another path is given.

---

## 1. The big picture in one minute

Think of a **restaurant**:

| Restaurant | In this setup | What it is |
|---|---|---|
| The **recipe** | `3.5_email_agent.py` | Your agent, written with **LangChain** |
| The **kitchen and waiters** | `uv run langgraph dev` | The **LangGraph server**: runs the recipe when an order comes in |
| The **dining room** | `agentchat.vercel.app` | **Agent Chat UI**: the screen where you type and read replies |
| The **security camera** | smith.langchain.com | **LangSmith**: records every step so you can replay it later |

The dining room doesn't cook, and the kitchen has no tables. They only talk through **orders** (HTTP requests). Because of that, any dining room can be pointed at any kitchen, just by giving it the kitchen's address.

```mermaid
flowchart LR
    subgraph Browser["Your browser"]
        UI["Agent Chat UI<br/>(web page from agentchat.vercel.app)"]
    end
    subgraph Laptop["Your laptop"]
        Server["LangGraph server<br/>localhost:2024<br/>(started by langgraph dev)"]
        Agent["3.5_email_agent.py<br/>agent"]
        Disk[(".langgraph_api/<br/>saved threads")]
    end
    OpenAI["OpenAI<br/>(gpt-5-nano)"]
    LS["LangSmith<br/>traces · Studio"]

    UI -- "1. your message (HTTP)" --> Server
    Server -- "2. runs" --> Agent
    Agent -- "3. model calls" --> OpenAI
    Server -- "4. streams reply back" --> UI
    Server <--> Disk
    Server -. "records each step<br/>(if tracing is on)" .-> LS
```

---

## 2. Who does what: LangChain, LangGraph, LangSmith

The three names sound alike, but each has one clear job:

| Tool | One-line job | Where you see it in this project |
|---|---|---|
| **LangChain** | **Build** the agent | `create_agent`, `@tool`, middleware, `HumanInTheLoopMiddleware` in `3.5_email_agent.py` |
| **LangGraph** | **Run** the agent | The engine inside `create_agent` (the loop, state, checkpoints, interrupts) **and** the `langgraph` command that turns your agent into a web server |
| **LangSmith** | **Watch** the agent | Traces of every model and tool call; Studio, a debugging view; paid cloud hosting when you deploy for real |

A simple way to remember it: **LangChain is the recipe book, LangGraph is the kitchen, LangSmith is the camera.**

You were already using LangGraph without noticing. Every `create_agent(...)` returns a LangGraph graph. That's why imports like `from langgraph.types import Command` and `from langgraph.checkpoint.memory import InMemorySaver` show up throughout the course.

---

## 3. What `uv run langgraph dev` actually does

Run from `notebooks/module-3/`, the command does six things in order:

1. **Reads [`langgraph.json`](notebooks/module-3/langgraph.json)**: the server's instruction sheet:
   ```json
   {
     "dependencies": ["."],
     "graphs": { "agent": "./3.5_email_agent.py:agent" },
     "env": "../../.env"
   }
   ```
   - `"graphs"`: "serve the variable `agent` from `3.5_email_agent.py`, and call it **`agent`**." That name is the `assistantId` in your URL.
   - `"env"`: load API keys from the project's `.env` file.
   - `"dependencies"`: install and import code from this folder.
2. **Imports your file** and finds the `agent` object.
3. **Adds memory for you**: it attaches its own checkpointer. That's why the `.py` file has **no** `InMemorySaver`; the server already provides one.
4. **Starts a web API** at `http://localhost:2024`, with addresses such as "create a thread", "send a message", "resume after an interrupt".
5. **Saves threads to disk** in a hidden `.langgraph_api/` folder, so chats survive a server restart. This is development mode only.
6. **Prints links**, including one to **LangSmith Studio**, a debugging view of the same agent. It also **watches your file**: save a change and the server reloads.

> **Why is the email-agent hook `async` in the `.py` file but not in the notebook?** The server always runs agents asynchronously. A `@wrap_model_call` hook used there has to be `async def` and `await handler(request)`.

---

## 4. Where the UI comes from

**Agent Chat UI** is a free, open-source chat website made by the LangChain team. They host a ready-made copy at **agentchat.vercel.app** (Vercel is just a website-hosting company).

The surprising part: **a website on the internet is talking to your laptop.** That works because:

- The page is downloaded into **your browser**, and its code runs there.
- Your browser can reach `localhost:2024`, because the browser and the server are on the same machine.
- So the requests go **browser → your laptop**. Your agent code never gets uploaded to Vercel.

### Reading your URL

```
https://agentchat.vercel.app/?apiUrl=http://localhost:2024&assistantId=agent&threadId=01a24dc0-...
```

| Part | Meaning | Where it comes from |
|---|---|---|
| `apiUrl=http://localhost:2024` | Which **kitchen** to send orders to | The address `langgraph dev` started on |
| `assistantId=agent` | Which **recipe** to use | The `"agent"` key in `langgraph.json` |
| `threadId=01a24dc0-...` | Which **conversation** this is | Created by the server on your first message. It's the same idea as `thread_id` in the notebooks (lesson 1.3). |

Try it: reload the page with the same `threadId` and the chat is still there. Remove `threadId` and you start a fresh conversation.

---

## 5. One conversation, step by step

The UI does exactly what you did by hand in `3.5_email_agent.ipynb`. It just clicks the buttons for you.

```mermaid
sequenceDiagram
    actor You
    participant UI as Agent Chat UI (browser)
    participant S as LangGraph server (localhost:2024)
    participant A as email agent

    You->>UI: "julie@example.com, password123"
    UI->>S: new thread + run (stream)
    S->>A: run agent
    A-->>S: authenticate → authenticated = True
    S-->>UI: streams the reply word by word
    You->>UI: "Reply to the email, any draft is fine"
    UI->>S: run on the same threadId
    A-->>S: wants send_email → INTERRUPT (HITL)
    S-->>UI: run paused, here is the tool call
    UI-->>You: shows an approval card: Approve / Edit / Reject
    You->>UI: click Approve
    UI->>S: resume with decisions = [approve]
    S->>A: continue → send_email runs
    S-->>UI: final reply
```

### Notebook vs UI: the same thing, two ways

| Step | In the notebook | In the UI and server |
|---|---|---|
| Send a message | `agent.invoke({"messages": [...]}, config)` | Type in the chat box |
| Memory | `checkpointer=InMemorySaver()` | Added by the server automatically |
| Conversation ID | `config = {"configurable": {"thread_id": "1"}}` | `threadId` in the URL |
| Approval pause | `response["__interrupt__"]` | An approval card appears |
| Approve / reject / edit | `agent.invoke(Command(resume={"decisions": [{"type": "approve"}]}), config)` | Click **Approve**, **Reject** (with a reason) or **Edit** |
| Login details (context) | `context=EmailContext()` | The UI sends no context, so the agent should fall back to `EmailContext`'s defaults (`julie@example.com` / `password123`). If login fails with a context error, add `context={...}` with the notebook and check what the server received. |

---

## 6. The [`agent-chat-ui`](notebooks/module-3/agent-chat-ui/) folder: what is it for?

**The instructor didn't write it.** It's a copy of the official open-source project ([github.com/langchain-ai/agent-chat-ui](https://github.com/langchain-ai/agent-chat-ui)), the **same code** that runs at agentchat.vercel.app. It's included so you can see how the dining room is built and run or change your own copy.

**You don't need it** to chat with your agent; the hosted site is the same app. You need it when you want to:

| Goal | What to do |
|---|---|
| Run the UI on your own machine | In that folder: `pnpm install`, then `pnpm dev` → open `http://localhost:3000` |
| Skip the setup form | Copy `.env.example` to `.env`; it already says `NEXT_PUBLIC_API_URL=http://localhost:2024` and `NEXT_PUBLIC_ASSISTANT_ID=agent` |
| Change the look (name, logo, colours) | Edit the React files under `src/components/` |
| Put it on the internet for real users | Use the built-in proxy (see below) |

### A map of the important files

| File | What it does | Restaurant version |
|---|---|---|
| `src/providers/Stream.tsx` | Reads `apiUrl` / `assistantId` / `threadId`, connects to the server, receives the streamed reply (`useStream` from LangGraph's JS SDK) | The waiter carrying orders and dishes |
| `src/providers/Thread.tsx` | Lists your past threads (the history sidebar) | The order book |
| `src/components/thread/` | Draws the chat: your messages, AI messages, tool calls | The tables and plates |
| `src/components/thread/agent-inbox/` | The **approval card** for HITL. It sends `resume: {decisions: [...]}`, just like your notebook | The manager's sign-off desk |
| `src/app/api/[..._path]/route.ts` | A **proxy** for production (explained below) | A front door that adds the secret key |

### Why the proxy matters (going to production)

Locally there's no secret to protect: your browser talks straight to `localhost:2024`. A **deployed** LangGraph server needs a **LangSmith API key**, and you must never put that key in browser code, because anyone could read it.

```mermaid
flowchart LR
    B["User's browser"] -- "no key" --> P["Your website's /api<br/>(route.ts proxy)"]
    P -- "adds LANGSMITH_API_KEY<br/>secretly on the server" --> D["Deployed LangGraph server"]
```

That's why `.env.example` says: *"Do NOT prefix `LANGSMITH_API_KEY` with `NEXT_PUBLIC_`."* Anything starting with `NEXT_PUBLIC_` is sent to the browser.

---

## 7. Other important ideas

- **Any agent works with this UI.** It just needs a `messages` list in its state, and every `create_agent` agent has one. To chat with a different agent, point `"graphs"` in `langgraph.json` at it ([`notebooks/module-1/langgraph.json`](notebooks/module-1/langgraph.json) does this for the personal chef).
- **Studio vs Chat UI.** Both connect to the same server. **Studio** (link printed by `langgraph dev`) is for *developers*: it shows the graph, the state and every step. **Chat UI** is for *users*: just the conversation.
- **Tracing.** Set `LANGSMITH_TRACING=true` (and your `LANGSMITH_API_KEY`) in `.env`, and every UI conversation shows up at smith.langchain.com with each model call, tool call, token count and time.
- **`langgraph dev` is for development only.** It runs on your laptop and stops when you close the terminal. For real users you'd deploy the same `langgraph.json` project to LangSmith's hosting (`langgraph deploy`), or run it in Docker yourself (`langgraph up`) and point the UI at that URL.
- **Hide tool calls.** The UI has a **Hide Tool Calls** switch so end users see only the conversation, not the agent's working steps.

---

## 8. Cheat sheet

```bash
# 1. Start the kitchen (from notebooks/module-3)
uv run langgraph dev

# 2. Open the dining room (hosted copy)
https://agentchat.vercel.app/?apiUrl=http://localhost:2024&assistantId=agent

# 3. (optional) Run your own copy of the UI instead
cd agent-chat-ui && pnpm install && pnpm dev   # → http://localhost:3000
```

| If you see… | It means… |
|---|---|
| "Failed to connect to LangGraph server" | `langgraph dev` isn't running, or `apiUrl` is wrong |
| Unknown assistant / graph not found | `assistantId` doesn't match the key in `langgraph.json` |
| The chat forgot everything | You opened a URL without the old `threadId` |
| An approval card appeared | HITL paused before `send_email`; choose Approve, Edit or Reject |
