# Evaluation data: real resident posts about 2 Dec 2026

This folder holds the evaluation set that compares the **LLM triage agent** with the **rules baseline**. A person collects and labels the posts by hand. The code never generates them.

## What to collect (40–80 posts)

Collect public posts and comments about the flood in New Cairo on 2 Dec 2026, from:
- Facebook: public groups and pages for New Cairo or the Fifth Settlement
- X (Twitter)
- quotes from residents inside news articles

Keep a post if it says **where** there was water or **how deep** it was, even vaguely. Posts that mention neither still help, because the model should say "unknown" for them. Keep about 10 of them.

## Privacy (mandatory)

- **Never copy a name, handle, profile photo, or phone number.**
- The `source_url` points to the public post or article. If the post comes from a private group, leave `source_url` empty and write `private group` in `source_kind`.
- Copy the text as-is. Only remove names or phone numbers and replace them with `[اسم]` or `[رقم]`.

## File: `posts.csv` (UTF-8)

Make a copy of `posts.template.csv` and name it `posts.csv`. Fill one row per post:

| Column | Example | Notes |
| --- | --- | --- |
| `id` | P-001 | Sequential |
| `text` | المية لحد الكاوتش قدام الأمريكية | As written, with names removed |
| `source_kind` | facebook_public / x / news_quote / private group | |
| `source_url` | https://… | Leave it empty for a private group |
| `posted_at` | 2026-12-02 18:40 | Leave it empty if unknown |
| `label_place_a` | LM-AUC | Labeller A, using the landmark id from `data/new_cairo/landmarks.json`, or `none` |
| `label_severity_a` | tire | One of: `ankle` / `tire` / `knee` / `car_seat` / `unknown` |
| `label_place_b` | LM-AUC | Labeller B, the same job. **Do it without looking at A's labels** |
| `label_severity_b` | tire | |
| `notes` | | Anything unusual |

Two different people label every post, and neither sees the other's labels. We report how much they agree. A disagreement is resolved in a `gold_place` / `gold_severity` column added at the end, after both have finished.

## Severity guide

| Label | Means | Example words |
| --- | --- | --- |
| `ankle` | Ankle depth, or the sidewalk is wet | لحد الكعب، الشبشب |
| `tire` | Up to the tyres | لحد الكاوتش، العجل |
| `knee` | Knee depth | لحد الركبة |
| `car_seat` | Water inside the cars, up to the seats | دخلت العربية، لحد الكراسي |
| `unknown` | Depth not stated | "الشارع غرقان" with no depth |
