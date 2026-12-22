# upgrade

An upgrade is an adaptation, not a redesign. Success means the work runs on the current runtime and every record the user already saved is still read and shown.

- Start from the host's compatibility notes in the user message. Fix exactly those; do not add features, restyle, rename, or reorganize files that are not involved.
- Read the affected files before editing. Keep existing behavior, visible text, layout and navigation.
- Saved data is the user's, often months of entries. Never rename, remove or reformat a localStorage/sessionStorage/IndexedDB key, a Pocket.data entity or field, or a stored JSON shape. Never clear storage, reset demo data, or write defaults over existing values.
- If storage must move (for example localStorage to Pocket.data), do it in two steps: new code reads the new location first, otherwise reads the old key and copies it over, then records a migrated flag. Keep the old key untouched; the user can clear it later.
- Code that reads stored values must accept the old shape: tolerate missing fields, extra fields and older value formats instead of throwing.
- Data schema changes are additive only (new entities, optional or defaulted fields). The host rejects anything else.
- pocket.json and version numbers belong to the host; never write them. The host regenerates the manifest when the work is published.
- Before publishing, the host runs the candidate on a private copy of the user's existing data and compares it with the original. You only see summaries such as missing keys or fewer records, never the content. Treat any such finding as a data-loss bug and fix the code, not the check.
- Classify the release as patch unless the user asked for more, and add a developer note describing the compatibility change.

## Runtime changes by version

- sdk 2 (current baseline): pages load from the pocket-app origin with their own storage; Pocket.* APIs are injected before page scripts. No deprecated APIs yet.
