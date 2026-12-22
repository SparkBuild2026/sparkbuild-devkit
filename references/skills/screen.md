# screen

- await Pocket.screen.keepAwake(true) when a focused mode starts (cooking step view, workout, presentation); await Pocket.screen.keepAwake(false) when it ends. Resolves { keepAwake }.
- The host releases it automatically when the project closes or reloads, so do not keep it on for the whole app session. Offer a visible toggle when the user may want normal dimming.
- No permission is needed. In exported web builds it uses the Screen Wake Lock API when available and otherwise resolves { keepAwake: false }.
- This does not keep the project running in the background. For alerts after the user leaves, use alarms or notify.
