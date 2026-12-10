## Decisions

- Load the versioned and validated `EG` fixture from the backend package; it ships in both existing images without adding a data service.
- Use a time-ordered queue for direct and propagated changes. A causal event ID and any dependency and backup parameter travel with each transition.
- Compare bounded schedules on a common nominal run and common seeded belief scenarios. Keep a separate seed stream for held-out comparison. An independent validator checks every selected schedule before replay.
- Implement read-only, deterministic role policies so the interactive demo needs no model credentials. Each activity record identifies the role, evidence, and fallback execution mode.
- Render a self-contained schematic with keyboard-accessible facility markers. The JSON export includes version, seed, request, trace, reviews, and metrics.

## Trade-offs

The small fixture supports exhaustive search on a declared decision grid. Larger networks require the general optimization solver and separate benchmark evidence. The pilot measures modeled service behavior and cannot establish Greater Cairo infrastructure performance.
