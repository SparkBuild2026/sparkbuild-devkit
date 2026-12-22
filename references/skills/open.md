# open

- await Pocket.open(url) from a user tap. Allowed schemes: https, mailto, tel, sms. The host always asks the user to confirm before leaving the project; resolves { opened } and rejects with cancelled if the user declines.
- Ordinary <a href="https://…">, tel:, mailto: and sms: links that the user taps take the same confirmed path, so plain links are fine.
- Phone: "tel:+8613800000000". SMS: "sms:+8613800000000". Email: "mailto:a@b.com?subject=" + encodeURIComponent(subject).
- Maps: "https://maps.apple.com/?daddr=" + encodeURIComponent(address) for directions, or "?ll=31.23,121.47&q=" + encodeURIComponent(name) for a pin. These open the Maps app.
- Never call open on page load or in a loop, and do not use window.location for external sites.
