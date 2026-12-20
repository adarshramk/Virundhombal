# Local development

Use Python 3.12 and uv on Windows. From a clean checkout run the following in PowerShell.

```powershell
uv sync --locked --python 3.12
uv run --locked python -m virundhombal.api.local_server
```

Open http://127.0.0.1:8000/ for the complete application. Stop with Ctrl+C. Use --port 8080 for another loopback port. The server accepts UTF-8 JSON bodies with Content-Length. Run from a source checkout so the allowlisted frontend directory is present. Test in a second terminal.

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/v1/health
uv run --locked python -m virundhombal.examples.api_demo
uv run --locked pytest -q
uv run --locked ruff check
uv run --locked ruff format --check
uv build --wheel
```

The demo manages a separate temporary loopback server. See [PowerShell requests](API_EXAMPLES.md). The only runtime dependencies are in the Python standard library. Tests and formatting use development dependencies. Packaged recipe files are loaded via importlib.resources.

## Browser origins

The frontend uses the same origin by default. For separate static hosting edit frontend/config.js and set apiBase to the full API root ending in /api/v1 without a trailing slash. Keep the default value for local use.

The default allowed origins are http://127.0.0.1:8000 and http://localhost:8000. To allow a separate frontend development server, set the environment variable before launching.

```powershell
$env:VIRUNDHOMBAL_ORIGINS = 'http://localhost:5173,http://127.0.0.1:5173'
uv run --locked python -m virundhombal.api.local_server
```

Use exact origins separated by commas without spaces. CORS controls browser access and provides no authentication. Same-origin clients may use relative /api/v1 URLs. No user data or HTTP access logs are written by the application. Use this loopback server only for development.

## Browser tests

Install Node.js 24 and Microsoft Edge for the test suite. No Node installation is required to use the application. Leave the development server running and execute these commands from the repository root in a second terminal.

```powershell
npm.cmd ci --prefix tests/browser --ignore-scripts
node --test tests/browser/utilities.test.js
node tests/browser/test.js
```

The browser journey launches headless Edge using Playwright Core. Set APP_URL for a different loopback address or BROWSER_CHANNEL to chrome for an installed Chrome. Only Edge was verified. The suite writes screenshots/milestone-5 and deliberately tests a failed network call and a rejected invalid recipe. See [test results](UI_TEST_RESULTS.md).

## Lambda compatibility

The Python entry point is virundhombal.api.lambda_handler.handler. The adapter accepts API Gateway HTTP API version 2.0 events, including base64 JSON, and returns statusCode, headers, body and isBase64Encoded false. Test it locally with the fixture in tests/fixtures/lambda-v2.json.

```powershell
uv run --locked pytest -q tests/api -k lambda
```

No AWS account, SDK, credentials, deployment or service calls are required. Lambda cold starts, gateway configuration and cloud limits have not been tested.
