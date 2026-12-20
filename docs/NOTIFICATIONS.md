# Kitchen alerts

Open Alerts in the header or use Mute in Live Kitchen. Sound defaults to 32% volume. The slider, one-minute warning, confirmation reminders, sound and optional vibration settings persist under virundhombal-alerts in localStorage.

A user gesture initializes or resumes a shared Web Audio context. Sequences of sine tones use gain ramps and short decays. The service schedules distinct cues for kitchen start, available work, one minute left, expiry, reminders, break return, disruptions and meal completion. The test button exercises playback without changing kitchen progress. No sound files, operating system notification permission or third-party audio service are required.

Task metadata is keyed by task and timer interval. A changed interval resets its warning and expiry state. Expired activities remain reserved and show individual overdue times. Simultaneous expirations share one cue. Reminders require at least 60 wall seconds since the last alert for that timer. Break alerts use the current cook and return time. Changed or ended breaks supersede the old deadline. Explicit pause suppresses application alerts.

The browser stores deduplication metadata with the kitchen. Returning after suspension groups missed alerts into one update. Browsers may throttle, suspend or silence tabs. A closed page cannot deliver an alarm. Device output, autoplay policy and browser state can all prevent sound. Visual status and timer cards remain available. Keep the page foregrounded for best results.

Browser tests observe the kitchen-tone event after oscillator scheduling, including group size. This verifies scheduling and mute behavior only. Audible quality and physical vibration need device testing.
