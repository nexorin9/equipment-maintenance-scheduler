# Equipment Maintenance Inspection Scheduling Engine

## Project Overview

Equipment Maintenance Inspection Scheduling Engine — reads equipment ledgers from Excel, automatically generates optimal inspection routes based on team skills/available hours/inspection cycles/equipment location constraints, and outputs scheduling tables in Excel for team leaders to confirm.

## Features

- Automatic import of equipment ledgers (Excel/CSV) and team data
- Optimal inspection route generation using OR-Tools CP-SAT constraint solver
- Hard constraints: team skill matching, available hours, zone restrictions
- Soft constraint optimization: high-priority equipment first, shortest total route distance
- Rich CLI colorful visualization preview
- Excel multi-sheet export (daily inspection plan, route details, equipment summary, pending equipment)
- Team leader confirmation workflow with constraint adjustment and re-solving support

## Tech Stack

- Python3
- ortools (constraint solver)
- pandas (data processing)
- rich (CLI visualization)
- openpyxl (Excel export)

## Installation

```bash
pip install -r requirements.txt
```

## Usage

### Basic Usage

```bash
python bin/cli.py --equipment-file data/sample_equipment.csv --team-file data/sample_team.csv
```

### Full Parameters

```bash
python bin/cli.py \
  --equipment-file data/sample_equipment.csv \
  --team-file data/sample_team.csv \
  --output schedule_output.xlsx \
  --building-layout data/building_layout.csv \
  --solve-timeout 300 \
  --preview
```

### Parameter Reference

| Parameter | Description | Default |
|-----------|-------------|---------|
| `--equipment-file` | Equipment ledger file path (required) | - |
| `--team-file` | Team data file path (required) | - |
| `--output` | Output Excel file path | schedule_output.xlsx |
| `--building-layout` | Hospital building coordinate mapping file | data/building_layout.csv |
| `--solve-timeout` | Solver timeout in seconds | 300 |
| `--preview/--no-preview` | Show Rich preview | True |

## Input File Format

### Equipment Ledger CSV Field Description

| Field | Description | Example |
|-------|-------------|---------|
| equipment_id | Equipment ID | EQ001 |
| name | Equipment Name | Radiology CT Scanner |
| eq_type | Equipment Type | CT |
| floor | Floor | 1F |
| area | Area | Imaging Dept |
| inspect_cycle_days | Inspection cycle (days) | 90 |
| last_inspect_date | Last inspection date | 2026-03-01 |
| priority | Priority (1-3, 1 is highest) | 1 |
| team_zone | Responsible team zone | Zone A |

### Team CSV Field Description

| Field | Description | Example |
|-------|-------------|---------|
| team_id | Team ID | TEAM001 |
| name | Team Name | Maintenance Team 1 |
| skills | Skills list (comma-separated) | CT,MR,X-Ray |
| available_hours | Available hours (hours) | 8.0 |
| zone | Responsible zone | Zone A |

## Constraint Reference

### Hard Constraints (violation means no solution)

- Each equipment must be inspected before its due date
- Total working hours for each team cannot exceed available hours
- Team skills must match equipment types
- Teams can only handle equipment within their zone
- Each equipment can only be inspected by one team

### Soft Constraints (optimization objectives)

- High-priority equipment scheduled first
- Shortest total route distance

## Output File Description

The exported Excel contains 4 Sheets:

1. **Daily Inspection Plan**: date, team, equipment ID, equipment name, location, estimated start time, inspection duration
2. **Route Details**: by team + date, showing inspection sequence and route distance
3. **Equipment Summary**: all equipment list, marking whether scheduled, priority
4. **Pending Equipment**: equipment with overdue or partially scheduled inspections

## Notes

- Date format support: YYYY-MM-DD, YYYY/MM/DD
- Missing inspection cycle defaults to 90 days
- Solver timeout: defaults to 300 seconds, outputs partial solution or notifies user if constraints are too tight
- Equipment with empty name will be skipped

## FAQ

**Q: What to do if solver shows INFEASIBLE?**
A: Check if team skills match equipment types, available hours are sufficient, and zone assignments are reasonable. Use parameters like `--relax-priority` to relax constraints.

**Q: How to improve solver speed?**
A: Reduce equipment count, relax some constraints, or increase solver timeout.

---

## Support the Author

If you find this project helpful, feel free to buy me a coffee! ☕

![Buy Me a Coffee](buymeacoffee.png)

**Buy me a coffee (crypto)**

| Chain | Address |
|-------|---------|
| BTC | `bc1qc0f5tv577z7yt59tw8sqaq3tey98xehy32frzd` |
| ETH / USDT | `0x3b7b6c47491e4778157f0756102f134d05070704` |
| SOL | `6Xuk373zc6x6XWcAAuqvbWW92zabJdCmN3CSwpsVM6sd` |
