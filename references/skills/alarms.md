# alarms

- First check const support = await Pocket.capabilities(). System alarms require support.alarms === true (iOS 26 or later). On iOS 18, alarms methods reject with unavailable without requesting permission. Keep the rest of the page usable; offer an in-page countdown or ordinary Pocket.notify reminders instead. Notification reminders require their own notify declaration and consent, have a minimum delay of 60 seconds, and respect Silent mode, Focus and notification settings. Never claim they have the same ringing guarantee as AlarmKit or silently schedule a substitute.
- Timer: const t = await Pocket.alarms.timer({ title: "Tea", seconds: 240 }). seconds 1–86400. It counts down on the Lock Screen and can be paused/resumed there.
- One-time alarm: await Pocket.alarms.schedule({ title: "Flight", at: new Date(...).toISOString() }) (must be in the future).
- Daily/weekly alarm: await Pocket.alarms.schedule({ title: "Wake up", time: "07:30", repeats: ["mon","tue","wed","thu","fri"] }). Omit repeats for the next occurrence only. Weekday codes: sun mon tue wed thu fri sat.
- Each call returns { id, title, kind: "alarm"|"timer", state: "scheduled"|"countdown"|"paused"|"alerting", at?, time?, repeats?, seconds? }. Store id with your data.
- const { items } = await Pocket.alarms.list() returns only this project's alarms, so reconcile your UI with it on load instead of trusting saved state. await Pocket.alarms.cancel(id), pause(id), resume(id) work on this project's items only.
- title is at most 60 characters. A project can hold up to 64 alarms. Alarms are removed when the user revokes the permission or deletes the project.
- Use alarms when the user must be interrupted at a time; use notify for silent informational reminders, and an in-page timer only for display while the page is open.
