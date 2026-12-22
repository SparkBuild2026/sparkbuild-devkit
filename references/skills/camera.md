# camera

- Camera photos: const photo = await Pocket.camera.takePhoto({ facing: "back" }). Already persisted: display photo.url and store photo.id in a mediaRef field. facing is optional or "front".
- Camera video: const video = await Pocket.camera.recordVideo({ facing: "back", maxDuration: 15 }). Already persisted: play video.url and store video.id in a mediaRef field. Optional maxDuration is 1–30 seconds.
