# photos

- Photos: const image = (await Pocket.photos.pick({ limit: 1 })).images[0]. limit is 1–5. Already persisted: preview.src = image.url; keep image.id for the record's mediaRef field. No second media.save is needed. Pocket.photos.save(image) explicitly exports a copy to the user's system Photos library; it is not app persistence and should be offered only when requested.
