# vision

- Input: a media item or ID from Pocket.camera, Pocket.photos, Pocket.files or Pocket.media, or a Blob/File/data URL from the page. Prefer media IDs.
- const r = await Pocket.vision.analyze(photo, { features: ["faces","labels","barcodes"] }) returns { width, height, faces: [{ x, y, width, height, confidence }], labels: [{ label, confidence }], barcodes: [{ value, type }] }. Face boxes are 0–1 fractions of the image with a top-left origin. Omit features to run all three. Labels are English identifiers (e.g. "dog", "beach"); translate or map them before display.
- const cut = await Pocket.vision.removeBackground(photo) returns a new saved PNG media item with transparency ({ id, url, mime, width, height }). Fails with unavailable if no clear subject is found.
- const page = await Pocket.vision.straightenDocument(photo) finds the document edges, corrects perspective and returns a new JPEG media item. Fails with unavailable if no document is found. For live multi-page scanning, use the scan skill instead.
- Results are saved to this project's media, so show them with the returned url and remove unwanted ones with Pocket.media.remove. No permission is needed beyond how the photo was obtained. For reading text use ocr; for describing images in natural language use ai.
