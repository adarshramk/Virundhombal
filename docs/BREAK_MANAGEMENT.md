# Cook breaks

Free cooks can take 2, 5, 10 or a custom number of minutes. Early completion also offers the original finish while it is still in the future. A supervised activity reserves the cook until completion or intervention. An equipment-only step keeps its equipment during a cook break.

The browser evaluates a proposed event on a disposable stateless branch and requests the resulting forecast before saving a break. A material delay or blockage requires approval. Otherwise the selected duration is sufficient. Acceptance uses the same replay and schedule validation as other adjustments.

- BREAK_STARTED stores a cook and duration. The kitchen rejects an occupied, unavailable or already resting cook.
- BREAK_EXTENDED adds to the current return timestamp. A revised forecast and alert replace the old deadline.
- BREAK_ENDED releases a cook early. The engine checks what can be done next. Physical work still requires Start task.
- On expiry, a single restore at the current time releases all elapsed breaks. Any intervening event also expires elapsed intervals during replay.

The task-style card shows return time, progress, remaining time, projected delay and the next assigned activity when known. Remaining fraction equals time left divided by the revised interval span. Each cook has an independent interval. Summary totals count concurrent rest for each cook and cap time at the actual return or meal finish. Reload replays the events and recalculates remaining time from the saved clock origin.
