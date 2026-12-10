# Mansoub Survey Sheet Contrast Verification

Every foreground/background pair defined in `frontend/shared/tokens.css`, computed using the WCAG 2.1 relative luminance formula. Minimum thresholds: 4.50:1 for normal text (WCAG AA) and 3.00:1 for large text (≥24px or ≥18.67px bold) and non-text UI boundaries.

## Ground, Paper, and Ink

| Role | Foreground | Background | Ratio | Requirement | Result |
| --- | --- | --- | ---: | --- | --- |
| Primary ink on survey cream ground | `#111111` (`--color-ink`) | `#F2EEE3` (`--color-ground`) | 16.29:1 | 4.50:1 AA | PASS |
| Primary ink on margin paper | `#111111` (`--color-ink`) | `#FBF9F3` (`--color-paper`) | 17.94:1 | 4.50:1 AA | PASS |
| Primary ink on subtle surface | `#111111` (`--color-ink`) | `#E7E1D1` (`--color-surface-subtle`) | 14.47:1 | 4.50:1 AA | PASS |
| Primary ink on pressed surface | `#111111` (`--color-ink`) | `#DDD5C1` (`--color-surface-pressed`) | 12.91:1 | 4.50:1 AA | PASS |
| Muted ink on survey cream ground | `#4D483F` (`--color-ink-muted`) | `#F2EEE3` (`--color-ground`) | 7.83:1 | 4.50:1 AA | PASS |
| Muted ink on margin paper | `#4D483F` (`--color-ink-muted`) | `#FBF9F3` (`--color-paper`) | 8.62:1 | 4.50:1 AA | PASS |
| Muted ink on subtle surface | `#4D483F` (`--color-ink-muted`) | `#E7E1D1` (`--color-surface-subtle`) | 6.95:1 | 4.50:1 AA | PASS |
| Subtle ink on survey cream ground | `#5C5549` (`--color-ink-subtle`) | `#F2EEE3` (`--color-ground`) | 6.35:1 | 4.50:1 AA | PASS |
| Subtle ink on margin paper | `#5C5549` (`--color-ink-subtle`) | `#FBF9F3` (`--color-paper`) | 7.00:1 | 4.50:1 AA | PASS |
| Subtle ink on subtle surface | `#5C5549` (`--color-ink-subtle`) | `#E7E1D1` (`--color-surface-subtle`) | 5.64:1 | 4.50:1 AA | PASS |
| Inverse ink on solid ink button | `#FBF9F3` (`--color-ink-inverse`) | `#111111` (`--color-ink`) | 17.94:1 | 4.50:1 AA | PASS |
| Text selection | `#111111` (`--color-selection-fg`) | `#9CC3E6` (`--color-selection-bg`) | 10.22:1 | 4.50:1 AA | PASS |

## Rules, Contours, Links, and Focus

| Role | Foreground | Background | Ratio | Requirement | Result |
| --- | --- | --- | ---: | --- | --- |
| Contour rule on survey cream ground | `#9A5B2E` (`--color-rule`) | `#F2EEE3` (`--color-ground`) | 4.63:1 | 3.00:1 UI / 4.50:1 AA | PASS |
| Contour rule on margin paper | `#9A5B2E` (`--color-rule`) | `#FBF9F3` (`--color-paper`) | 5.10:1 | 3.00:1 UI / 4.50:1 AA | PASS |
| Contour ink on survey cream ground | `#7A441D` (`--color-contour-ink`) | `#F2EEE3` (`--color-ground`) | 6.78:1 | 4.50:1 AA | PASS |
| Contour ink on margin paper | `#7A441D` (`--color-contour-ink`) | `#FBF9F3` (`--color-paper`) | 7.46:1 | 4.50:1 AA | PASS |
| Link and focus ring on survey cream ground | `#1D4E85` (`--color-water-ink`) | `#F2EEE3` (`--color-ground`) | 7.30:1 | 4.50:1 AA | PASS |
| Link and focus ring on margin paper | `#1D4E85` (`--color-water-ink`) | `#FBF9F3` (`--color-paper`) | 8.04:1 | 4.50:1 AA | PASS |
| Active nav rule on survey cream ground | `#2E6FB0` (`--color-water`) | `#F2EEE3` (`--color-ground`) | 4.51:1 | 3.00:1 UI / 4.50:1 AA | PASS |

## Flood Depth Ramp

| Depth Class | Foreground | Background | Ratio | Requirement | Result |
| --- | --- | --- | ---: | --- | --- |
| Dry | `#111111` (`--color-depth-dry-ink`) | `#E7E1D1` (`--color-depth-dry`) | 14.47:1 | 4.50:1 AA | PASS |
| Ankle | `#111111` (`--color-depth-ankle-ink`) | `#9CC3E6` (`--color-depth-ankle`) | 10.22:1 | 4.50:1 AA | PASS |
| Tire | `#111111` (`--color-depth-tire-ink`) | `#5B9BD5` (`--color-depth-tire`) | 6.38:1 | 4.50:1 AA | PASS |
| Knee | `#FBF9F3` (`--color-depth-knee-ink`) | `#2E6FB0` (`--color-depth-knee`) | 4.97:1 | 4.50:1 AA | PASS |
| Car seat | `#FBF9F3` (`--color-depth-car-seat-ink`) | `#1D4E85` (`--color-depth-car-seat`) | 8.04:1 | 4.50:1 AA | PASS |

## Semantic Status

| Role | Foreground | Background | Ratio | Requirement | Result |
| --- | --- | --- | ---: | --- | --- |
| Fault stamp on survey cream ground | `#C3302A` (`--color-fault`) | `#F2EEE3` (`--color-ground`) | 4.80:1 | 4.50:1 AA | PASS |
| Fault stamp on margin paper | `#C3302A` (`--color-fault`) | `#FBF9F3` (`--color-paper`) | 5.28:1 | 4.50:1 AA | PASS |
| Fault chip ink on fault fill | `#FBF9F3` (`--color-fault-on-fill`) | `#C3302A` (`--color-fault`) | 5.28:1 | 4.50:1 AA | PASS |
| Fault text on fault notice surface | `#A8241F` (`--color-fault-ink`) | `#F8E2E0` (`--color-fault-bg`) | 5.77:1 | 4.50:1 AA | PASS |
| Fault text on survey cream ground | `#A8241F` (`--color-fault-ink`) | `#F2EEE3` (`--color-ground`) | 6.17:1 | 4.50:1 AA | PASS |
| OK chip ink on survey green fill | `#111111` (`--color-ok-on-fill`) | `#6E9B4F` (`--color-ok`) | 5.81:1 | 4.50:1 AA | PASS |
| OK text on survey cream ground | `#31541B` (`--color-ok-ink`) | `#F2EEE3` (`--color-ground`) | 7.50:1 | 4.50:1 AA | PASS |
| OK text on margin paper | `#31541B` (`--color-ok-ink`) | `#FBF9F3` (`--color-paper`) | 8.26:1 | 4.50:1 AA | PASS |
| OK text on OK notice surface | `#31541B` (`--color-ok-ink`) | `#E1ECD6` (`--color-ok-bg`) | 7.11:1 | 4.50:1 AA | PASS |
| Warning chip ink on amber fill | `#111111` (`--color-warn-on-fill`) | `#E0A526` (`--color-warn`) | 8.61:1 | 4.50:1 AA | PASS |
| Warning text on survey cream ground | `#6E4100` (`--color-warn-ink`) | `#F2EEE3` (`--color-ground`) | 7.49:1 | 4.50:1 AA | PASS |
| Warning text on margin paper | `#6E4100` (`--color-warn-ink`) | `#FBF9F3` (`--color-paper`) | 8.25:1 | 4.50:1 AA | PASS |
| Warning text on warning notice surface | `#6E4100` (`--color-warn-ink`) | `#F5E6BF` (`--color-warn-bg`) | 7.01:1 | 4.50:1 AA | PASS |
| Warning border on survey cream ground | `#8C5500` (`--color-warn-border`) | `#F2EEE3` (`--color-ground`) | 5.31:1 | 3.00:1 UI | PASS |
| Info text on info notice surface | `#143A64` (`--color-info-ink`) | `#D8E7F5` (`--color-info-bg`) | 9.16:1 | 4.50:1 AA | PASS |

## Council Agents

| Agent | Foreground | Background | Ratio | Requirement | Result |
| --- | --- | --- | ---: | --- | --- |
| Hydrologist monogram | `#FBF9F3` (`--color-agent-ink`) | `#1D4E85` (`--color-agent-hydrologist`) | 8.04:1 | 4.50:1 AA | PASS |
| Network Engineer monogram | `#FBF9F3` (`--color-agent-ink`) | `#7A441D` (`--color-agent-network`) | 7.46:1 | 4.50:1 AA | PASS |
| Field Ops Lead monogram | `#FBF9F3` (`--color-agent-ink`) | `#315821` (`--color-agent-field`) | 7.83:1 | 4.50:1 AA | PASS |
| Risk Auditor monogram | `#FBF9F3` (`--color-agent-ink`) | `#3B4856` (`--color-agent-auditor`) | 8.88:1 | 4.50:1 AA | PASS |
| Incident Commander monogram | `#FBF9F3` (`--color-agent-ink`) | `#B02620` (`--color-agent-commander`) | 6.34:1 | 4.50:1 AA | PASS |

## Provenance Legend Chips

| Provenance | Foreground | Background | Ratio | Border vs Paper | Result |
| --- | --- | --- | ---: | ---: | --- |
| Sourced | `#1F3B12` (`--color-prov-sourced-ink`) | `#DCE8D2` (`--color-prov-sourced-bg`) | 9.76:1 | 6.84:1 | PASS |
| Derived | `#143A64` (`--color-prov-derived-ink`) | `#D8E7F5` (`--color-prov-derived-bg`) | 9.16:1 | 4.97:1 | PASS |
| Assumed | `#5C3600` (`--color-prov-assumed-ink`) | `#F6E8C3` (`--color-prov-assumed-bg`) | 8.70:1 | 5.84:1 | PASS |
| Calibrated | `#5B3010` (`--color-prov-calibrated-ink`) | `#F0DFCE` (`--color-prov-calibrated-bg`) | 8.61:1 | 5.10:1 | PASS |
| Reconstructed | `#23303D` (`--color-prov-reconstructed-ink`) | `#DFE4E9` (`--color-prov-reconstructed-bg`) | 10.51:1 | 6.73:1 | PASS |
