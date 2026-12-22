# translate

- const r = await Pocket.translate("Good morning", { to: "ja" }) returns { text, translations: [text], source, target }.
- Batch: await Pocket.translate(["apple", "pear"], { from: "en", to: "zh-Hans" }) returns { translations: [...] } in the same order. Up to 100 strings and 50,000 characters per call; batch instead of calling once per item.
- from is optional and detected from the text. Use BCP 47 codes such as en, zh-Hans, zh-Hant, ja, ko, de, fr, es.
- The first use of a language pair may show a system sheet asking the user to download it. Show a loading state; the call can take a while.
- Errors: unavailable (pair unsupported or download declined/failed), invalid (empty input or too much text). Fall back to showing the original text.
- No permission is needed. Prefer this over Pocket.ai.chat for plain translation; use AI only when you need rewriting, tone or explanations.
