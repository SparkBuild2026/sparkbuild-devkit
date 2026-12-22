# SparkBuild Pocket SDK Skill Index

Load **only** the skill files relevant to the mini-app you are building.
Always read [`pocket-basics.md`](pocket-basics.md) whenever calling any `Pocket.*` API.

| Skill | Group | `pocket.json` Capability | Summary |
| :--- | :--- | :--- | :--- |
| [`activities`](activities.md) | native | `liveActivities` | Show a Live Activity on the Lock Screen and Dynamic Island with Pocket.activities. Use for ongoing timers or progress. |
| [`ai`](ai.md) | native | `ai` | Call the host's AI from a project with Pocket.ai.chat, including JSON output and image input. Use for summaries, quizzes, classification, extraction or recognizing photos. |
| [`alarms`](alarms.md) | native | `alarms` | Real system alarms and countdown timers on iOS 26 or later with Pocket.alarms (AlarmKit). They ring in silent mode and when the App is closed, and show on the Lock Screen and Dynamic Island. Use for wake-up alarms, cooking/tea/workout timers and pomodoros. |
| [`audio`](audio.md) | native | `microphone` | Record audio clips with Pocket.audio.record. Use for voice notes, recordings or sound journals. |
| [`auth`](auth.md) | native | `biometrics` | Verify the user with Face ID, Touch ID or passcode via Pocket.auth. Use to protect private screens or actions. |
| [`calendar`](calendar.md) | native | `calendar` | Add an event through the system calendar editor with user confirmation. No calendar reading, editing or deletion. |
| [`camera`](camera.md) | native | `camera`, `microphone` | Take photos or record short videos with Pocket.camera. Use when the user captures new images or clips. |
| [`contacts`](contacts.md) | native | `contacts` | Let the user pick contacts with the system picker via Pocket.contacts.pick. Use for invitations, sharing lists or address entries. |
| [`data`](data.md) | foundation | — | Store structured business records with Pocket.data and a schema. Use when a project needs durable records, queries or transactions. |
| [`files`](files.md) | native | `files` | Pick files and export text or binary files with Pocket.files. Use for import, export, backups or documents. |
| [`haptics`](haptics.md) | native | — | Play haptic feedback with Pocket.haptics.play. Use to confirm taps, success or errors. |
| [`icons`](icons.md) | foundation | — | Choose the project's library icon (Lucide icon and color) through set_goal.icon or project.icon. Use when creating a project or when the user asks to change its icon. |
| [`lucide`](lucide.md) | foundation | — | Use the bundled Lucide SVG icons inside project pages. Use for buttons, navigation, list rows and empty states. |
| [`media`](media.md) | foundation | — | Persist, list and reopen photos, audio, video and files with Pocket.media. Use whenever a project keeps captured or generated media. |
| [`notify`](notify.md) | native | `notify` | Schedule and cancel local notifications with Pocket.notify. Use for reminders that fire at a given time. |
| [`ocr`](ocr.md) | native | `camera` | Recognize text from document scans or images with Pocket.scan.text and Pocket.ocr.recognize. Use for receipts, notes or business cards. |
| [`open`](open.md) | native | — | Open web pages, phone calls, SMS, email or Apple Maps from a project with Pocket.open or ordinary links. Use for contact buttons, "navigate here" and external references. |
| [`photos`](photos.md) | native | `photos` | Pick images from the photo library and save images back with Pocket.photos. Use when the user chooses existing photos. |
| [`pocket-basics`](pocket-basics.md) | foundation | — | Shared rules for every Pocket SDK call: permissions, capability declarations, support queries and error codes. Loaded automatically with native skills. |
| [`print`](print.md) | native | `files` | Print the current page with AirPrint via Pocket.print, or save it as a paginated A4 PDF with Pocket.files.exportPDF. Use for invoices, receipts, reports, worksheets and itineraries. |
| [`reminders`](reminders.md) | native | `reminders` | Create, list, complete and remove system Reminders with Pocket.reminders. Use for to-do lists that appear in the Reminders app. |
| [`scan`](scan.md) | native | `camera` | Scan barcodes and QR codes with the camera via Pocket.scan.code. Use for inventory, tickets or links. |
| [`screen`](screen.md) | native | — | Keep the screen from dimming with Pocket.screen.keepAwake while a recipe, workout, reading view or on-screen timer is active. |
| [`share`](share.md) | native | — | Open the iOS share sheet with Pocket.share for text, links, saved photos or files. Use for "share with friends", "send to…", "save to Files" style buttons. |
| [`speech`](speech.md) | native | `speech`, `microphone` | Speech to text with Pocket.speech.transcribe: dictate live with the microphone or transcribe a saved recording. Use for voice notes, voice input, and searching by voice. |
| [`translate`](translate.md) | native | — | Translate text on device with Pocket.translate (Apple Translation), with no AI service or network cost once languages are downloaded. Use for phrasebooks, vocabulary cards and translating user content. |
| [`upgrade`](upgrade.md) | foundation | — | Adapt an existing work to the current Pocket runtime without changing its features, look or saved data. Use when the user asks to upgrade or repair a work, or the host reports compatibility issues. |
| [`vision`](vision.md) | native | — | On-device image analysis with Pocket.vision: detect faces, classify image content, read barcodes/QR codes in photos, remove backgrounds (subject cut-out) and straighten photographed documents. Use for stickers, avatars, photo tagging, receipt/document capture and scanning codes from saved images. |
| [`widgets`](widgets.md) | native | `widgets` | Show project data on Home and Lock Screen widgets with Pocket.widgets. Use for glanceable metrics, progress, checklists or timers. |
