# API examples

Start the server as shown in [local development](LOCAL_DEVELOPMENT.md). Run the following in a second PowerShell window from the repository root. The helper uses UTF-8 bytes for Tamil text and enough JSON depth for nested proposals.

```powershell
$api = 'http://127.0.0.1:8000/api/v1'
function Invoke-CookingRequest($Path, $Payload) {
    $json = ConvertTo-Json -InputObject $Payload -Depth 60 -Compress
    $bytes = [Text.Encoding]::UTF8.GetBytes($json)
    (Invoke-RestMethod -Method Post -Uri "$api/$Path" -ContentType 'application/json' -Body $bytes).data
}
Invoke-RestMethod "$api/health"
$cards = (Invoke-RestMethod "$api/recipes?category=dessert&q=payasam").data
$dish = (Invoke-RestMethod "$api/recipes/jeera-rice").data
Invoke-CookingRequest 'recipes/validate' @{recipe=$dish.recipe}
$menu = Get-Content -Raw -Encoding UTF8 tests/fixtures/api-plan.json | ConvertFrom-Json
$meal = Invoke-CookingRequest 'plans' $menu
Invoke-CookingRequest 'insights' @{recipes=$menu.recipes; kitchen=$menu.kitchen; alternatives=@(@(1,2),@(2,1))}
$s = Invoke-CookingRequest 'sessions/start' @{plan=$meal.plan}
$key = $meal.plan.tasks[0].task_id
function Send-CookingFact($View, $Kind, $Target, $Elapsed) {
    $e = @{schema_version=1; id=[guid]::NewGuid().ToString(); revision=$View.revision; at=($View.now+$Elapsed); kind=$Kind; target=$Target; seconds=0; choice=''; request=$null}
    Invoke-CookingRequest 'sessions/events' @{snapshot=$View.snapshot; events=@($e)}
}
$s = Send-CookingFact $s 'TASK_STARTED' $key 0
$s = Send-CookingFact $s 'TASK_COMPLETED' $key 60
$choices = Invoke-CookingRequest 'sessions/recovery' @{snapshot=$s.snapshot; early_task=$key; custom_seconds=300}
$s = Invoke-CookingRequest 'sessions/accept' @{snapshot=$s.snapshot; proposal=$choices.choices.continue}
$s = Send-CookingFact $s 'EQUIPMENT_FAILED' 'Burner-2' 0
$preview = Invoke-CookingRequest 'sessions/recovery' @{snapshot=$s.snapshot}
$s = Invoke-CookingRequest 'sessions/reject' @{snapshot=$s.snapshot; proposal=$preview.proposal}
$preview = Invoke-CookingRequest 'sessions/recovery' @{snapshot=$s.snapshot}
$s = Invoke-CookingRequest 'sessions/accept' @{snapshot=$s.snapshot; proposal=$preview.proposal}
$s = Invoke-CookingRequest 'sessions/restore' @{snapshot=$s.snapshot; at=$s.now}
$s.resources
```

## JSON examples

GET /health, GET /recipes and GET /recipes/jeera-rice have no request bodies. This is the observed health envelope.

```json
{"success":true,"data":{"service":"Virundhombal","status":"ok","api_version":"v1","capabilities":["recipes","plans","insights","sessions","recovery","restore"]},"meta":{"api_version":"v1","request_id":"d7c949ee2e3f4b9dbc63fc6a1e1d1a6d"}}
```

POST /plans accepts the following request from the local demonstration.

```json
{"recipes":["jeera-rice","paal-payasam","cucumber-raita"],"kitchen":{"start":39600,"deadline":46800,"cooks":2,"burners":2},"mode":"BALANCED","buffers":{"transition":60,"override":300}}
```

The returned data included recommended_start 44040 and completion 46500. The following JSON templates show the remaining POST bodies. Replace each dollar-prefixed string with the corresponding whole JSON object from a response. Never paste an object as a quoted string.

```json
{
  "recipes/validate":{"recipe":"$dish.recipe"},
  "insights":{"recipes":["chapati"],"kitchen":{"start":39600,"deadline":46800,"cooks":2,"burners":2},"alternatives":[[1,1],[1,2]]},
  "sessions/start":{"plan":"$meal.plan","at":44040},
  "sessions/events":{"snapshot":"$s.snapshot","events":[{"schema_version":1,"id":"step-start-1","revision":1,"at":44040,"kind":"TASK_STARTED","target":"paal-payasam/2","seconds":0,"choice":"","request":null}]},
  "sessions/recovery":{"snapshot":"$s.snapshot","request":{"accelerated":true}},
  "sessions/accept":{"snapshot":"$s.snapshot","proposal":"$preview.proposal"},
  "sessions/reject":{"snapshot":"$s.snapshot","proposal":"$preview.proposal"},
  "sessions/restore":{"snapshot":"$s.snapshot","at":44100}
}
```

For independent work during blockage send the chosen option as continuation in place of proposal. A rejected proposal increments revision, so request a new preview before accepting.
