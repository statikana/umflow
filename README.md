# `umflow` — UMich Computer Engineering Flowchart Generator

CLI tool that combines live University of Michigan `UMScheduleOfClasses` API data, official College of Engineering Bulletin prerequisite rules, and a customizable Computer Engineering degree config to export **Mermaid** flowcharts.

## Features

- **Fetch-once persistent local store (`data/`)**: Run `umflow sync` once; all subsequent renders, inspections, and on-demand course flowcharts run **100% offline** with zero repeat API calls unless you explicitly pass `--refresh`.
- **Rate-limit safe**: Stays comfortably under the 500 req/min `UMScheduleOfClasses` quota with sliding-window throttling and automatic retry/backoff.
- **Full, per-track, and on-demand single-course flowcharts**:
  - Full B.S.E. Computer Engineering flowchart grouped by requirement category
  - Focused track flowcharts (`embedded`, `architecture`, `vlsi`, `robotics`, `systems`, `quantum`, `senior_design`)
  - On-demand prerequisite flowchart for **any** course in the synced catalog (even outside the CE core list, e.g. `EECS 445`, `EECS 388`, `ROB 310`), with optional `--unlocks` and `--depth`
- **Rich Mermaid semantics**: Enforced prerequisites (`-->`), advisory prerequisites (`-.->`), co-requisites (`-->|co-req|`), explicit `OR` choice hexagons (`{{"OR"}}`), `★ MDE` capstone badges, credit hours, and live Fall/Winter term availability badges.

## Quickstart

Ensure `.env` has your UMich API credentials (`UMICH_API_KEY` and `UMICH_API_SECRET`), then:

```bash
# 1. Fetch and permanently store CoE Bulletin + UMScheduleOfClasses data
uv run umflow sync

# 2. Generate all CE flowcharts + combined output/README.md (100% offline)
uv run umflow render all -o output/

# 3. Generate an on-demand flowchart for ANY specific class
uv run umflow course "EECS 473" -o output/course_eecs_473.mmd
uv run umflow course "EECS 445" --unlocks -o output/course_eecs_445.md
uv run umflow course "EECS 370" --direction LR --no-advisory

# 4. Inspect parsed prerequisites, credits, offerings, and unlocks
uv run umflow inspect "EECS 370"

# 5. Check stored dataset counts & timestamps
uv run umflow status
```

## Customization

Edit [`config/ce_program.yaml`](config/ce_program.yaml) to adjust degree categories, add electives, define custom tracks, or override prerequisites. To refresh stored data later:

```bash
uv run umflow sync --refresh          # refresh both SOC API and CoE Bulletin
uv run umflow sync --refresh-soc      # refresh only UMScheduleOfClasses terms/offerings
uv run umflow sync --refresh-bulletin # refresh only CoE Bulletin prerequisites
```
