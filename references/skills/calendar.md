# calendar

- const result = await Pocket.calendar.add({title:"Meeting",start:"2026-12-01T09:00:00+08:00",end:"2026-12-01T10:00:00+08:00",notes:"Agenda"});
- The host opens the system event editor. Only an explicit user save returns {saved:true}; cancellation throws cancelled. There is no system event ID in the result. ISO 8601 dates; end defaults to one hour after start.
- The project needs the calendar capability. The host does not request calendar read or full-access permission. Pocket.calendar.list/update/remove are unavailable. Manage saved events in the system Calendar app; never offer buttons that claim to edit or delete those events inside the project.
- Keep any local schedule in the project's own data store. A local record is not a live view of the system calendar. Handle cancellation without showing success or automatically retrying and duplicating an event.
