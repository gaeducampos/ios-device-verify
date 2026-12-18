# Device Verify: rule sections

A rule's file name starts with its section.

| Prefix | Section | Covers |
|---|---|---|
| `pre-` | Before the device is touched | tools and settings gates, scenario approval |
| `run-` | While driving the device | checking each step, device state |
| `out-` | Outputs | results, the report, evidence videos |
| `safe-` | Boundaries | what this skill never does |

## Rule index

- `pre-setup-gates.md`
- `pre-scenario-approval.md`
- `run-check-every-screenshot.md`
- `run-device-state.md`
- `out-results.md`
- `out-evidence.md`
- `safe-boundaries.md`
