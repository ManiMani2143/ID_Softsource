# IDSS scalable agent assessment

## VS Code quick start (Windows PowerShell)
Open this folder (the one containing pyproject.toml). Install Python and run `py -m pip install uv`, then `py -m uv sync --all-packages`. Open four terminals using the + button. Run one command in each of the first three:

```powershell
py -m uv run --no-sync uvicorn app.main:app --port 8001 --app-dir services/customer_service
py -m uv run --no-sync uvicorn app.main:app --port 8002 --app-dir services/product_service
py -m uv run --no-sync uvicorn app.main:app --port 8003 --app-dir services/order_service
```
In the fourth terminal:
```powershell
$env:LLM_PROVIDER='openai'
$env:OPENAI_API_KEY='your-key'
$env:LLM_MODEL='gpt-4.1-mini'
py -m uv run --no-sync python agent_cli.py
```
Keep all terminals running. Check http://localhost:8001/docs, 8002/docs and 8003/docs. Database files appear under data/ after successful startup. If Windows Application Control blocks SQLAlchemy DLLs, ask IT to approve the dependency or use an approved environment; do not disable security policy.

## Providers
Set environment variables in the agent terminal. OpenAI: OPENAI_API_KEY; Groq: GROQ_API_KEY; Claude: ANTHROPIC_API_KEY; Azure: AZURE_OPENAI_ENDPOINT (resource root), AZURE_OPENAI_API_KEY, AZURE_OPENAI_DEPLOYMENT. Set LLM_PROVIDER to openai, groq, claude or azure and LLM_MODEL to a tool-capable model/deployment supported by your account. Azure uses the v1 API. No credentials are included. Provider changes take effect on restart.

## Architecture
CLI -> agent/orchestrator.py -> providers/factory.py -> tool calls -> agent/executor.py -> service APIs -> SQLite. Registry holds tool definitions and approved routes; prompts define behavior. Session memory is the message list; reset clears it. The three core services retain curated tools and order validation. Additional services use config/services.json with explicit OpenAPI operation allowlists. Example entry:
```json
{"inventory":{"url":"http://localhost:8010","operations":[{"name":"get_item","method":"GET","path":"/items/{id}"}]}}
```
Merge this entry into the existing config, start the service, then restart the agent. Discovery supports simple JSON object/array schemas, local component references, path/query parameters and JSON request bodies. Complex unions, recursive schemas, multipart and authentication extensions require adapters. Tool ranking limits each turn to 40 tools; keyword routing is a baseline, not a guarantee of recall. For production use semantic routing, service authentication, per-user authorization, durable memory, distributed tracing, idempotency and transactional inventory reservation. No arbitrary URL or SQL execution tool is exposed. Writes require terminal approval. No automatic write retries. Order creation checks but does not deduct stock.

## Demo prompts
Create a customer named Ravi with email ravi@example.com; show all customers; create a product named Keyboard with SKU KB01, price 1000 and stock 10; create an order for Ravi for two keyboards; show Ravi's orders. Approve each write when prompted. Use actual returned IDs if names are ambiguous.

## Tests and submission
`py -m uv run --no-sync python -m unittest test_agent test_scalable -v` runs mocked agent tests. Live provider and Windows tests require your credentials and environment. GitHub: create an empty repository, then run `git init`, `git add .`, `git commit -m "Scalable IDSS agent"`, `git branch -M main`, `git remote add origin YOUR_REPOSITORY_URL`, `git push -u origin main`. Never commit keys or database files. Share your actual repository URL with the reviewer.
