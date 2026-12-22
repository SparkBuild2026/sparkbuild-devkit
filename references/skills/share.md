# share

- Call only from a user tap: const { completed } = await Pocket.share({ text: "I scored 42!", url: "https://example.com", files: [media.id] }). A plain string is shorthand for { text }. At least one of text, url (http/https) or files is required; up to 10 files, each an ID or media object returned by Pocket.media, camera, photos or files.
- completed is false when the user dismisses the sheet; this is not an error. No permission is needed.
- To share a generated image, first save it with Pocket.media.save, then pass the returned media. Do not build data: URLs or blob downloads for sharing.
- Exported web builds fall back to navigator.share or copying text to the clipboard; files are not shareable there.
