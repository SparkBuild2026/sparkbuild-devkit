# notify

- Notifications: const item = await Pocket.notify.schedule({ title: "Water", body: "Time to drink water", after: 3600 }). after is at least 60 seconds. Cancel with await Pocket.notify.cancel(item.id).
