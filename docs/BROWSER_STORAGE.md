# Browser storage

Use the same browser profile and origin when returning to the kitchen. The app uses IndexedDB database Virundhombal, schema version 1, object store workspace, key current. The record has a write version and a data object.

- custom holds personal copies, ingredients, descriptions, instructions and stable recipe and step IDs.
- menu and config hold the draft selection, times, capacities, modes and buffer settings.
- meal and plannedRecipes hold the last validated result and its local recipe details.
- run holds the current view, its replayable backend snapshot, the kitchen time anchor and a separate snapshot of recipes at session start. Changes in the cookbook do not rewrite active instructions.
- recent retains up to five local completion summaries when returning from the completion screen. There is no history browser yet.

Writes are serialized. A transaction checks the previous version before replacing the record. A conflicting tab or storage error triggers a visible warning and stops further saves in that tab. Keep the tab open if saving fails. A storage failure cannot provide persistence across reloads. The browser may also evict data. No server account or backup exists. Ingredient details and private instructions are removed from validation and scheduling payloads. Recipe names, step names and scheduling data reach the backend.

## Resume and discard

After reload select Resume kitchen. The app sends the saved snapshot and the reconciled absolute time to sessions/restore. A paused session stays frozen. Expired activities await confirmation. An error leaves the snapshot intact for retry. Discard requires confirmation and clears the active session. Unsaved edits in an open form are not persisted.

The header switch writes virundhombal-theme to LocalStorage. A small inline script applies the preference before the main shell paints. The dialog switch updates the same theme without changing cooking state.

## Clear local data

To remove a single personal recipe, open its three-dot menu and confirm Delete. To erase the entire workspace, close other tabs for this origin. In Edge DevTools open Application, select Storage and clear site data for the application origin. Reload. This deletes personal recipes, plans, session history and preferences. The server's default collection remains available. Switching between localhost and 127.0.0.1 also changes the origin and its storage.
