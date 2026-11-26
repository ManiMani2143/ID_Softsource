# Assessment verification

Run `py -m uv run --no-sync python -m unittest test_agent test_scalable test_final -v` locally.
The scale test uses 32 independently addressed simulated endpoints on one threaded local HTTP server, not 32 independently deployed processes. It checks discovery, duplicate registration, selection, concurrent requests (8 workers), and recovery after HTTP 503. The OpenAI protocol test uses a mock transport and dummy key; it checks tool calls, approval/denial and readback. It does not measure real LLM accuracy or production throughput. Provider factory construction is tested for four providers, not their live APIs.

Live OpenAI testing requires an API key and running services; GitHub push requires repository authentication. Neither has been performed. Existing limitations: order stock is not deducted; complex OpenAPI schema support is limited; discovery startup fails if a configured service is unavailable.

## Local submission
Create an API key at https://platform.openai.com/api-keys and configure it in PowerShell using `$env:OPENAI_API_KEY = 'YOUR_KEY'`. See SCALABLE_SETUP.md for service startup. The example env file is documentation; the application reads environment variables directly.

From the extracted project root, review files and run:

```powershell
git init
git add .
git status
git commit -m "Scalable Agentic AI assessment"
git branch -M main
git remote add origin https://github.com/ManiMani2143/ID_Softsource.git
git push -u origin main
```
Authenticate locally when prompted; never commit secrets. GitHub Actions runs offline agent tests on push.
.......                                                                  [100%]
7 passed in 1.79s
