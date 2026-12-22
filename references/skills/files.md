# files

- Files: const file = await Pocket.files.pick(). Already persisted; returns id, url, name, mime, byteLength and text for text files. Use file.url and file.id. Export: await Pocket.files.export({ name: "notes.txt", text }).
