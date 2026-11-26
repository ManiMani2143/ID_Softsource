# IDSS Agent setup (Windows PowerShell)

Install Python 3.11+ and uv (`pip install uv`). Open this folder in VS Code.

Run `uv sync --all-packages` from the project root. Open three terminals:

```powershell
uv run uvicorn app.main:app --port 8001 --app-dir services/customer_service
uv run uvicorn app.main:app --port 8002 --app-dir services/product_service
uv run uvicorn app.main:app --port 8003 --app-dir services/order_service
```

Run each command in a separate terminal. In a fourth terminal:

```powershell
$env:OPENAI_API_KEY = 'YOUR_KEY'
$env:OPENAI_MODEL = 'gpt-4.1-mini'
uv run python agent_cli.py
```

Use a tool-capable OpenAI-compatible model. Optional OPENAI_BASE_URL overrides the endpoint. Do not commit credentials. Tool results are sent to the configured model provider; use synthetic data only unless authorized.

Try: list customers; list products; create a customer with a name and email; place an order for a named customer and product; show their orders. Approve writes individually at the terminal prompt. Type exit to quit.

Tests: `uv run python -m unittest test_agent -v` (mocked tool tests); `uv run python test_services.py` (requires all services running, modifies data).

Design: a single LLM tool-calling orchestrator, 15 fixed tools, conversation history, validation, confirmation for writes, 12-step limit. Order creation fetches real prices and validates active customer and available stock. The supplied APIs do not provide atomic cross-service stock reservation or deduction; this implementation does not claim to do so. No live LLM test was performed. The original ASSESSMENT.md was absent, so this implementation follows the README objective rather than unknown detailed rubric. Existing database files are excluded from this distribution; services initialize clean databases on startup.
