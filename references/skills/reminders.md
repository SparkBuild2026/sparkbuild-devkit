# reminders

- Reminders: distinct from notifications/calendar. const item = await Pocket.reminders.add({ title: "Buy milk", notes: "Low fat", due: new Date(Date.now()+3600000).toISOString() }). due/notes optional. await Pocket.reminders.list() returns {items:[{id,title,completed,notes?,due?}]} only for items this app created. await Pocket.reminders.complete(item.id, true); await Pocket.reminders.remove(item.id). Delete only on explicit user action; do not read/modify arbitrary system or other apps' reminders.
