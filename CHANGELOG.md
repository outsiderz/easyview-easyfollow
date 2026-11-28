# Changelog

## 1.0.4

- Correct Home Assistant documentation, issue tracker, and maintainer metadata.
- Include HACS and Hassfest validation workflows without ignored checks.
- Keep patient readings tied to stable API identifiers when response order changes.
- Isolate cloud login sessions and retry expired authentication once.
- Treat absent or malformed glucose readings as unknown rather than zero.
- Fix options flow compatibility and reject inverted alert thresholds.
- Add regression tests and correct the documented list of implemented entities.
- Require Home Assistant 2026.3.0 or later for local brand icons.

Cloud readings are supplementary; they can be delayed or unavailable.
