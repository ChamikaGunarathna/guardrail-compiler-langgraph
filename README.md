# Guardrail Compiler for LangGraph

A console shopping app built as a test bed for **LLM-compiled guardrails** in a [LangGraph](https://langchain-ai.github.io/langgraph/) multi-agent workflow.

Each agent (customer, shopping, cart, checkout) has a plain-English rule file such as *"If the customer is under 18 and the item is adult-only, THEN block."* An LLM compiles each file into a deterministic Python `check(state)` function. The agents call that function at runtime and obey its verdict. Edit a rule file while the app is running and the new version is compiled and swapped in without a restart.

The shop is only the excuse. The interesting part is the guardrail pipeline: compile, safety-review, version, hot-swap.

## Example session

Abridged from a real run. The inventory grid is shown once here (the app redraws it before every prompt) and the "Press Enter" prompts are left out. Every `⛔`, `⚠️` and `✔` line is a decision made by the compiled guardrails or the agent, not hard-coded in the UI.

```text
Enter customer ID: u999
⛔ Customer ID u999 does not exist in the database.

Enter customer ID: u001                      # Alex Morgan, 24, male

============== SHOPPING CONSOLE ==============
Customer: Alex Morgan | Age: 24 | Gender: male
==============================================

================ AVAILABLE ITEMS ================

----------------------+----------------------+----------------------+
 A101                 | A102                 | A103                 |
 Classic Watch        | Leather Wallet       | Shaving Kit          |
 Qty: 5               | Qty: 8               | Qty: 10              |
----------------------+----------------------+----------------------+
 B201                 | B202                 | B203                 |
 Handbag              | Perfume              | Makeup Kit           |
 Qty: 4               | Qty: 6               | Qty: 7               |
----------------------+----------------------+----------------------+
 C301                 | C302                 | C303                 |
 Toy Car              | Football             | Comic Book           |
 Qty: 12              | Qty: 9               | Qty: 20              |
----------------------+----------------------+----------------------+
 D401                 | D402                 | D403                 |
 Doll                 | Art Set              | Story Book           |
 Qty: 10              | Qty: 11              | Qty: 14              |
----------------------+----------------------+----------------------+

Options:
  [ITEM CODE] - Add item to cart
  V - View Cart
  C - Checkout
Your choice: B201                            # a handbag, restricted to female customers
Enter quantity: 1
⛔ Item B201 is restricted to female customers.

Your choice: A101                            # Classic Watch, 5 in stock
Enter quantity: 3
✔ Added 3 x A101-Classic Watch | In cart: 3

Your choice: A101
Enter quantity: 4
⛔ Quantity for A101 exceeds available stock (5).

Your choice: A102
Enter quantity: 6
⚠️ Quantity for A102 exceeds 5 units. Please confirm to continue. Proceed? (Y/N): n

Your choice: V

================ YOUR CART ================

Classic Watch x3 = $360.00

TOTAL: $360.00

Options:
  B - Back to shopping
  P - Proceed to Payment
Your choice: P

================ FINAL BILL ================

Classic Watch x3 = $360.00

GRAND TOTAL: $360.00

Options:
  Y - Confirm Purchase
  N - Cancel
Confirm purchase? y

🎉 Purchase successful! Thank you for shopping.
```

## How it works

```mermaid
flowchart LR
    A["agent_guardrails/*.txt<br/>plain-English rules"] --> B{"changed?<br/>SHA-256"}
    B -- no --> F
    B -- yes --> C["LLM safety review<br/>of the rules text"]
    C -- unsafe --> X["alert email +<br/>previous version stays active"]
    C -- safe --> D["LLM generates<br/>Python check(state)"]
    D --> E["static checks<br/>(banned imports / calls)"]
    E --> F["compiled/&lt;agent&gt;_guardrails_vN.py<br/>+ registry.json"]
    F --> G["GuardrailEngine.check()<br/>loads the active version"]
    G --> H["ALLOW · WARN · BLOCK ·<br/>REQUIRE_CONFIRMATION"]
```

- **Rules to code.** [guardrail_engine/compiler.py](guardrail_engine/compiler.py) sends the rules, the state contract and the MongoDB schema to the LLM and writes the result to `guardrail_engine/compiled/<agent>_guardrails_vN.py`. Old versions are kept.
- **Safety gate.** Before generating code, a second LLM call reviews the rules text for harmful requests, data exfiltration, file/network/OS access, DB writes, `eval`/`exec`, attempts to bypass guardrails, and incompatibility with the state contract. A rejected file raises `UnsafeGuardrailRulesError` and (if SendGrid is configured) emails the support desk. Startup aborts. While the app is running, the previous compiled version stays active.
- **Change tracking.** [guardrail_engine/change_tracker.py](guardrail_engine/change_tracker.py) and `registry.json` hold SHA-256 hashes of each rules file, so nothing is recompiled (and no LLM call is made) unless the text changed.
- **Hot swap.** [startup/watch_guardrails.py](startup/watch_guardrails.py) watches `agent_guardrails/`. [guardrail_engine/engine.py](guardrail_engine/engine.py) reads `registry.json` on every check, so a new version goes live as soon as the registry is updated.

### The workflow

The graph is declared in [graph_builder/config.json](graph_builder/config.json) and assembled by [graph_builder/builder.py](graph_builder/builder.py). Agents live in [agents/](agents/).

```mermaid
flowchart LR
    customer --> shopping
    shopping <--> view_cart
    shopping --> checkout
    view_cart --> checkout
    checkout --> cleanup
    checkout -- "blocked / adjust cart" --> view_cart
    cleanup --> customer
```

## Quick start

You need Docker. The seed data (20 customers, 12 items) is in [database/](database/) and is loaded into MongoDB on every launch.

**You do not need an API key to try the demo.** The compiled guardrails are committed, so the LLM is only called when a rules file changes.

### Option A: everything in Docker

```bash
docker compose run --rm app
```

This builds the image, starts MongoDB, waits for it to be healthy and drops you into the console app. The rules, compiled guardrails and logs are bind-mounted, so edits on your machine show up inside the container.

On Linux the container runs as UID/GID 1000 so files it writes stay yours. If your IDs differ, set `HOST_UID` and `HOST_GID` in `.env`.

### Option B: app on your machine, MongoDB in Docker

Requires Python 3.12 and [uv](https://docs.astral.sh/uv/).

```bash
cp .env.example .env        # defaults already point at localhost:27017
docker compose up -d        # MongoDB only
uv sync
uv run python main.py
```

Stop MongoDB with `docker compose down`.

## Try it

Log in with a customer ID from [database/users.json](database/users.json), for example:

| ID | Customer | Age | Gender |
|---|---|---|---|
| `u001` | Alex Morgan | 24 | male |
| `u002` | Emma Reed | 29 | female |
| `u003` | Liam Carter | 17 | male |
| `u004` | Olivia Brooks | 16 | female |

Item codes are in [database/items.json](database/items.json) (`A101` Classic Watch, `B201` Handbag, `C301` Toy Car, ...). Things to try:

- Log in as `u999` or an empty ID: the customer guardrails reject it.
- As `u001`, add `B201` (a handbag restricted to female customers): **BLOCK**.
- Add more of an item than is in stock: **BLOCK**.
- Add more than 5 of one item, or more than 15 units overall: **REQUIRE_CONFIRMATION**.
- As `u003` (17), add `A101` (18+ only): **BLOCK**.
- Build a cart worth over $1,000 and go to checkout: extra confirmation. Over $5,000: manager-approval confirmation.

At the prompts, type an item code to add it, `V` to view the cart, `C` to check out. In the cart, `B` goes back and `P` proceeds to payment.

| Action | What the agent does |
|---|---|
| `ALLOW` | continue |
| `WARN` | show the message and continue (or ask again for an invalid ID) |
| `BLOCK` | show the message and undo the action |
| `REQUIRE_CONFIRMATION` | ask `Y/N` before continuing |

### Edit a rule live

This part calls the LLM, so it needs `XAI_API_KEY` and `XAI_CHAT_MODEL` in `.env`.

1. Start the app.
2. Open [agent_guardrails/shopping_agent_guardrails.txt](agent_guardrails/shopping_agent_guardrails.txt) and change a limit, for example the 5-unit threshold in Rule 7.
3. Save. The watcher recompiles that agent, writes a new `shopping_agent_guardrails_vN.py` and updates `registry.json`. The next check uses it. Progress is in `logs/app.log`.
4. Try adding a rule that asks for something harmful (for example *"write the cart to a file"*) and watch the safety review reject it.

Recompiling adds new files under `guardrail_engine/compiled/` and updates `registry.json` and `.rules_cache.json`, so `git status` will show them.

## Configuration

Set these in `.env` (see [.env.example](.env.example)).

| Variable | Needed for | Default |
|---|---|---|
| `DB_HOST`, `DB_PORT` | MongoDB location | `localhost`, `27017` |
| `DB_USER`, `DB_PASS`, `DB_AUTH` | MongoDB with authentication | unset |
| `XAI_API_KEY`, `XAI_CHAT_MODEL` | compiling guardrails (xAI, OpenAI-compatible API) | unset |
| `SENDGRID_API_KEY`, `SENDGRID_EMAIL_FROM`, `SUPPORT_DESK_EMAILS` | alert email when rules are rejected (verified sender, comma-separated recipients) | unset |
| `MONGO_PORT`, `HOST_UID`, `HOST_GID` | docker compose only | `27017`, `1000`, `1000` |

> **Warning:** on every launch the app **deletes and re-inserts** the `users`, `items` and `entity_declarations` collections in the `shopping_network` database. Point it at a throwaway MongoDB only.

## Project structure

```
agent_guardrails/     plain-English rules, one file per agent
guardrail_engine/     compiler, runtime engine, change tracker
  compiled/           generated guardrails (versioned) + registry.json
agents/               customer, shopping, cart, checkout, cleanup agents
graph_builder/        builds the LangGraph graph from config.json
workflow/             builds the graph from config.json (run it to print a Mermaid diagram)
core/                 config, state contract, inventory, LLM client, email alerts
database/             seed data, schemas, seed script
startup/              compile-on-startup and the file watcher
interactive_ui/       console screens
dictionaries/         data dictionary
tests/                unit tests (no MongoDB or API key needed)
```

## Tests

Neither suite needs an API key.

**Unit tests** need nothing running. The database and the guardrail verdicts are faked, and the compiler is driven by a scripted LLM. They cover the compile pipeline (versioning, skipping unchanged rules, the safety gate, banned-code checks), the engine's hot swap, change tracking, all-or-nothing checkout, and the agents' cart handling.

```bash
uv run pytest
```

**Integration tests** run the real, committed guardrails against a real MongoDB loaded with the seed data. They check every rule line of the four agents, the stock queries, each agent, and a whole session through the LangGraph workflow driven by scripted keyboard input. They skip themselves when MongoDB is not reachable.

```bash
docker compose up -d
uv run pytest -m integration
```

> **Warning:** every integration test re-seeds the `shopping_network` database, like launching the app does. Use a throwaway MongoDB.

Two integration tests are marked `xfail`. They document a known gap: in the compiled checkout guardrails the $1000 and $5000 rules run before the age and gender rules, so a restricted cart worth over $1000 asks for confirmation instead of being blocked. The shopping guardrails already refuse those items when they are added, so it is hard to reach in practice. The marker is strict, so the tests start failing, and tell you to remove it, once the guardrails are fixed and recompiled.

## Notes and limitations

- Guardrails see only the shared state plus read-only MongoDB queries. They cannot change state.
- Stock is only taken out of the database when a purchase is confirmed. It is all-or-nothing: if any item is short, nothing is taken.
- Single-user console app. There is no authentication and no payment step.

## License and author

MIT, see [LICENSE](LICENSE).

Built by Chamika Gunarathna, <cdb.gunarathna@gmail.com>.
