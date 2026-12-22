# ocr

- Document OCR: const scan = await Pocket.scan.text() opens system document scanning for up to 5 pages, returning {text,pages:[{text,lines}]}. For an existing image, const result = await Pocket.ocr.recognize(photo), from Pocket.camera.takePhoto or Pocket.photos.pick().images; returns {text,lines}. Recognition is on-device; do not auto-send to AI.
