# Virundhombal · Manual AWS deployment

Milestone 7A prepares files locally. The following Console steps are for the operator. Use **us-east-1**. Reuse the existing resources. Keep a copy of the prior code and settings for rollback. No cloud call is made by the build or verification scripts.

## 1. Prepare and upload Lambda

From the repository root in PowerShell, use the locked Python 3.12 environment.

```powershell
uv run --locked python scripts/build_lambda.py
Get-FileHash .\dist\virundhombal-lambda.zip -Algorithm SHA256
```

The build uses a fixed file list, sorted portable paths, fixed timestamps and Unix 0644 file permissions. It packages the virundhombal directory at ZIP root, including api, services, scheduling modules and all 12 data/recipes JSON files. The development server, examples, tests, browser code and workstation settings are excluded. Rebuilding from identical bytes with the same toolchain yields identical output. Keep the manifest in sync with future runtime changes.

In Lambda → Functions → **VirundhombalAPI** → Code, choose **Upload from → .zip file**. Select `dist/virundhombal-lambda.zip` and save. Wait for the update to finish. Use the ZIP directly. The wheel and console event files do not belong in this upload.

## 2. Set the entry point

In Code → Runtime settings → Edit, enter `virundhombal.api.lambda_handler.handler` as Handler and save. Confirm Python 3.12 and x86_64. Under Configuration verify 256 MB memory, a 10 second timeout and the existing VirundhombalLambdaExecutionRole. The application requires no AWS credentials, additional layers or external Python packages. Preserve the existing logging permissions.

## 3. Test the handler

In the Lambda Test tab create a private test event. Paste the entire contents of `dist/health-event.json`, save and test. Expect statusCode 200, isBase64Encoded false and a JSON string in body. Its decoded data.status is ok and meta.request_id is console-health. Repeat with `dist/recipes-event.json` for 12 items and `dist/plan-event.json` for data.status VALID. The POST event body must remain a string. An import error usually means the handler or ZIP root is wrong. Missing catalogue data points to the packaged JSON resources.

## 4. Verify API Gateway

Open the existing HTTP API. Verify **ANY /api/v1/{proxy+}** targets VirundhombalAPI, payload format **2.0**, with permission for this API to invoke the function. Check Stages → **$default**. Deploy changes to that stage if automatic deployment is disabled. Copy the stage invoke URL. Do not append a stage name or duplicate /api/v1.

Run the following network checks only during the operator's actual deployment.

```powershell
$invoke = (Read-Host 'Paste the default stage invoke URL').TrimEnd('/')
$base = "$invoke/api/v1"
(Invoke-RestMethod "$base/health").data
(Invoke-RestMethod "$base/recipes").data.Count
$payload = (Get-Content -Raw .\dist\plan-event.json | ConvertFrom-Json).body
(Invoke-RestMethod "$base/plans" -Method Post -ContentType 'application/json' -Body $payload).data.status
```

Expect ok, 12 and VALID. Gateway unwraps the Lambda proxy envelope. For a 404 check the stage and path. For a 502 check invocation permission, the integration, handler and logs.

## 5. Generate the production static ZIP

Keep the PowerShell variable from step 4. This step itself is offline.

```powershell
uv run --locked python scripts/build_frontend.py --api-base "$base"
uv run --locked python scripts/verify_packages.py
Get-FileHash .\dist\virundhombal-frontend.zip -Algorithm SHA256
```

The builder accepts an HTTPS hostname with /api/v1. It stages only the production config.js inside the ZIP. The checkout's frontend/config.js keeps the relative /api/v1. The optional --preview flag overwrites the frontend ZIP with a same-origin test build. Always rebuild with --api-base before uploading to separate hosting.

Verification checks frontend imports and exact assets, then extracts Lambda outside the repository. A Python 3.12 child uses isolated mode, disables site packages and bytecode writes and receives no application environment variables. It verifies module origins and runs 35 local HTTP API v2 invocations across the 12 endpoints, including Tamil round trips, validated plans, insights and session replay. It never calls the configured endpoint.

## 6. Deploy Amplify

In Amplify choose **Create new app → Deploy without Git**. Use a descriptive app and branch name, choose the drag-and-drop ZIP option, upload `dist/virundhombal-frontend.zip` and save and deploy. The ZIP has index.html, config.js, style.css and js/ at root. The illustrations are in the JavaScript. No build command or repository connection is needed. Copy the exact HTTPS origin of the deployed branch, without a path or trailing slash. Cross-origin API calls can fail until step 7.

## 7. Configure managed CORS

In API Gateway select this HTTP API → CORS → Configure. Use **API Gateway as the single authority**. It handles OPTIONS preflight and ignores backend CORS headers when managed CORS is enabled. The Python router's default loopback allowlist serves local development. No Lambda origin setting is needed for this deployment.

| Setting | Value |
|---|---|
| Allowed origins | Exact deployed Amplify branch origin only. Add a custom domain separately only if actually used. |
| Allowed methods | GET, POST, OPTIONS |
| Allowed headers | Content-Type |
| Exposed headers | None |
| Allow credentials | Off |

Save and deploy to $default if needed. The application reads JSON bodies and uses no cookies or authorization headers. Do not use a wildcard origin. Verify a real browser preflight with the deployed origin.

```powershell
$origin = (Read-Host 'Paste the Amplify origin').TrimEnd('/')
$headers = @{ Origin = $origin; 'Access-Control-Request-Method' = 'POST'; 'Access-Control-Request-Headers' = 'content-type' }
(Invoke-WebRequest -UseBasicParsing -Method Options -Uri "$base/plans" -Headers $headers).Headers
```

Check the exact allowed origin, POST and Content-Type. Repeat with an unlisted origin and confirm it receives no matching allow-origin. CORS limits browser access. It does not authenticate callers or prevent direct requests.

## 8. Verify the hosted application

Open the Amplify URL in a fresh profile. Inspect Network and Console. Confirm index.html, CSS and ES modules load, config.js contains the intended API base, and requests reach the intended host. Check all 12 recipes, Tamil text, a generated plan, insights, a confirmed task start, break or equipment recovery, and refresh. Localhost IndexedDB data stays on its original origin. Use non-sensitive test recipes. Re-upload the last known good ZIP if needed.

## 9. Review logs and exposure

In Lambda → Monitor → View CloudWatch logs, inspect the invocation log stream for errors, duration, init time and max memory used. Check the configured seven-day retention on the function log group (normally /aws/lambda/VirundhombalAPI). Review API Gateway stage metrics and access logs if enabled. Avoid request bodies and personal recipe text in logs.

The handler does not log payloads or emit tracebacks in HTTP responses. Invalid input may return bounded validation details. The router enforces a 2 MiB body limit and bounds JSON depth, strings and query fields. Planning and replay cap recipes at 12, activities at 80 and history at 256 events. The execution path uses standard-library imports and package-relative resource reads. The repository-relative static server is excluded. No writable application directory is required.

Before public sharing, review throttling and cost controls. Requests are unauthenticated. Offline verification cannot establish cold-start latency, real gateway permissions or worst-case performance at 256 MB and 10 seconds. Exercise a representative long session in the target environment before relying on that timeout.

## 10. Remove evaluation resources

After evaluation confirm ownership and dependencies first. Save any required evidence. Remove dedicated Amplify domain associations and the evaluation app. Delete the evaluation HTTP API or only the dedicated route and integration if shared. Remove obsolete function invocation permissions, then delete the dedicated Lambda function. Review retained CloudWatch log groups, alarms and the execution role separately. Remove only resources dedicated to this evaluation after confirming no other workload depends on them. Retention expires log entries and may leave empty groups. Verify billing and remaining resources in the correct region.

## Console references

- [Lambda Python ZIP packaging](https://docs.aws.amazon.com/lambda/latest/dg/python-package.html)
- [Lambda console testing](https://docs.aws.amazon.com/lambda/latest/dg/testing-functions.html)
- [HTTP API Lambda payloads](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-develop-integrations-lambda.html)
- [Amplify manual uploads](https://docs.aws.amazon.com/amplify/latest/userguide/manual-deploys.html)
- [HTTP API managed CORS](https://docs.aws.amazon.com/apigateway/latest/developerguide/http-api-cors.html)
