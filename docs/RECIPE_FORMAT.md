# Recipe library and personal cookbook

The twelve original catalogue JSON files are packaged under virundhombal/data/recipes. GET /recipes/{id} returns schema_version, tamil, description, category, cuisine, illustration, estimates and recipe. Only the nested recipe goes to validation. See the [complete v1 record example](DATA_CONTRACTS.md). All durations and preferred freshness windows are editable estimates. These examples provide no food safety guidance.

| ID | Dish | Course |
|---|---|---|
| vegetable-biryani | Vegetable Biryani | main |
| jeera-rice | Jeera Rice | main |
| chapati | Chapati | main |
| paneer-butter-masala | Paneer Butter Masala | side |
| vegetable-kurma | Vegetable Kurma | side |
| cucumber-raita | Cucumber Raita | side |
| gobi-manchurian | Gobi Manchurian | starter |
| vegetable-cutlet | Vegetable Cutlet | starter |
| tomato-soup | Tomato Soup | starter |
| paal-payasam | Paal Payasam | dessert |
| carrot-halwa | Carrot Halwa | dessert |
| eggless-christmas-cake | Eggless Christmas Cake | dessert |

The cake needs an oven. Other hot dishes need burners. An active step occupies one or more cooks. Passive steps use zero cooks and may hold equipment. Recipes can split preparation into parallel branches and join them with dependency IDs. For example, the cake's oven preheat and mixing converge before baking. Use explicit passive rest steps for mandatory waits.

## Browser responsibilities

Store personal drafts and validated recipes under browser-owned IDs in IndexedDB. On edit keep recipe and step IDs stable. On duplication generate a new recipe ID, update each step's recipe_id and keep local dependency IDs. Validate before saving. Delete only local records. Refreshing the default catalogue must never overwrite a personal copy. No server CRUD or login exists.

For scheduling, strip ingredients, notes and presentation fields. Retain required step descriptions as empty strings. The service strips ingredients and descriptions from its returned plan. A minimal custom entry inside recipes looks like this.

```json
{"instance_id":"salad-1","recipe":{"schema_version":1,"id":"salad","name":"வெள்ளரி","base_servings":2,"course":"side","priority":0,"freshness_window":600,"steps":[{"schema_version":1,"id":"slice","recipe_id":"salad","name":"Slice cucumber","description":"","duration":180,"equipment":{},"dependencies":[],"attention":"active","cooks":1,"interruptible":true}]}}
```

For full validation include ingredients with schema_version, name, positive quantity, unit and notes. Use an empty notes string when absent. Leave private notes in IndexedDB unless explicitly needed during validation. Validation echoes supplied fields in the response and never saves them. The API returns the first detected issue with a field path. A personal cookbook edit after planning does not change the plan snapshot.
