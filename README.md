# FastBox Delivery System Simulator
**Assignment: Python Developer – Nexgensis Technologies Pvt. Ltd.**

---

## Overview

This project simulates one day of logistics operations for the fictional delivery company **FastBox**.
It reads a JSON input describing warehouses, agents, and packages, assigns packages to the nearest agent,
simulates deliveries, and generates a detailed report.

---

## Project Structure

```
fastbox_solution/
├── delivery_system.py      # Main solution (all logic)
├── data.json               # Default input (base_case.json)
├── report.json             # Auto-generated delivery report
├── report_top_performer.csv# Auto-generated top performer CSV
├── run_all_tests.py        # Batch runner for all test cases
└── README.md               # This file
```

---

## How to Run

### Basic run (uses data.json):
```bash
python delivery_system.py
```

### Custom input file:
```bash
python delivery_system.py path/to/your_data.json
```

### Run all test cases:
```bash
python run_all_tests.py
```

---

## Requirements

- Python 3.7+
- No external libraries required (only standard library: `json`, `math`, `csv`, `os`, `sys`, `random`)

---

## Algorithm

### 1. JSON Parsing
Handles **two input formats** (both the base_case list format and the test-case dict format):
- **List format**: `{"warehouses": [{"id": "W1", "location": [0,0]}, ...]}`
- **Dict format**: `{"warehouses": {"W1": [0,0], ...}}`

### 2. Package-to-Agent Assignment
For each package independently:
- Compute Euclidean distance from each agent's starting position to the package's warehouse.
- Assign the package to the **nearest agent**.
- Ties are broken alphabetically by agent ID (for determinism).

**Formula**: `distance = sqrt((x2-x1)^2 + (y2-y1)^2)`

### 3. Delivery Simulation
For each agent, in assignment order:
1. Travel: `current_position → warehouse` (pickup leg)
2. Travel: `warehouse → destination` (delivery leg)
3. Update current position to the destination

Accumulate total distance across all deliveries.

### 4. Report Generation
For each agent:
- `packages_delivered`: count of packages assigned and delivered
- `total_distance`: sum of all travel legs (rounded to 2 decimal places)
- `efficiency`: `total_distance / packages_delivered` (lower = better)
- `best_agent`: agent with the lowest efficiency score
  - Tie-break 1: more packages delivered wins
  - Tie-break 2: alphabetically earlier agent ID wins

---

## Bonus Features Implemented

| Feature | Description |
|---|---|
| ✅ Random Delivery Delays | Each delivery gets a random 0–5 minute delay, included in the report |
| ✅ ASCII Route Visualisation | Each agent's route printed as a scaled 20×20 ASCII grid |
| ✅ New Agent Joining Mid-Day | `add_mid_day_agent()` reassigns undelivered packages to the new agent if they are closer |
| ✅ Export Top Performer to CSV | Best agent's stats saved to `report_top_performer.csv` |

---

## Assumptions Documented

1. **Nearest agent** is computed from the agent's **original starting position** (not updated position) for assignment. This is the fairest comparison since all agents start fresh.
2. Multiple packages can be assigned to the same agent — packages are assigned greedily, one at a time.
3. After delivering a package, the **agent's position updates** to the delivery destination for subsequent distance calculations within the same simulation.
4. **Efficiency** = `total_distance / packages_delivered`. An agent with 0 deliveries gets efficiency=0 and is excluded from `best_agent` ranking.
5. The input field for warehouse in packages may be `"warehouse"` or `"warehouse_id"` — both are handled.
6. If two agents are equidistant to a warehouse, the **alphabetically earlier** agent is chosen (deterministic tie-breaking).
7. The report JSON always includes all agents, even those with 0 deliveries (for completeness).

---

## Sample Output (base_case.json)

```json
{
    "A1": {"packages_delivered": 2, "total_distance": 121.21, "efficiency": 60.61},
    "A2": {"packages_delivered": 2, "total_distance": 79.21, "efficiency": 39.60},
    "A3": {"packages_delivered": 1, "total_distance": 14.14, "efficiency": 14.14},
    "best_agent": "A3"
}
```

---

## Contact

Submitted for the Python Developer Assignment Round — Nexgensis Technologies Pvt. Ltd.
