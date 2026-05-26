"""
FastBox Delivery System Simulator
==================================
Author: [Your Name]
Assignment: Python Developer – Nexgensis Technologies Pvt. Ltd.

Assumptions made (as instructed):
1. "Nearest agent" is determined by Euclidean distance from the agent's
   current position to the warehouse holding the package.
2. Each package is assigned independently — multiple packages can be
   assigned to the same agent (greedy nearest-agent-per-package approach).
3. After picking up a package, the agent travels: agent_pos → warehouse → destination.
   The agent's position updates to the destination after each delivery.
4. "Efficiency" = total_distance / packages_delivered (lower is better).
5. "Best agent" = agent with lowest efficiency score (most distance-efficient per package).
   In case of a tie, the agent with more packages delivered wins.
6. Input JSON supports two formats:
     - List format  : {"warehouses": [{"id": "W1", "location": [x, y]}, ...]}  (base_case.json)
     - Dict format  : {"warehouses": {"W1": [x, y], ...}}                       (test cases)
   The parser normalises both into the same internal structure.
7. If an agent delivers 0 packages, efficiency is set to 0 and they are
   excluded from the "best_agent" ranking.
"""

import json
import math
import csv
import random
import os
import sys
from copy import deepcopy


# ──────────────────────────────────────────────
# 1. UTILITY: Euclidean distance
# ──────────────────────────────────────────────

def euclidean_distance(point_a: list, point_b: list) -> float:
    """
    Calculate straight-line (Euclidean) distance between two 2-D points.
    Formula: sqrt((x2-x1)^2 + (y2-y1)^2)
    """
    return math.sqrt((point_b[0] - point_a[0]) ** 2 + (point_b[1] - point_a[1]) ** 2)


# ──────────────────────────────────────────────
# 2. JSON PARSING (handles both input formats)
# ──────────────────────────────────────────────

def parse_input(file_path: str) -> tuple:
    """
    Read and parse the JSON input file.
    Supports two warehouse/agent formats:
      - List  : [{"id": "W1", "location": [0, 0]}, ...]
      - Dict  : {"W1": [0, 0], ...}
    Returns: (warehouses dict, agents dict, packages list)
    """
    with open(file_path, "r") as f:
        data = json.load(f)

    # Normalise warehouses → {id: [x, y]}
    raw_warehouses = data["warehouses"]
    if isinstance(raw_warehouses, list):
        # base_case format: list of {"id": ..., "location": ...}
        warehouses = {w["id"]: w["location"] for w in raw_warehouses}
    else:
        # test-case format: dict {"W1": [x, y], ...}
        warehouses = {k: v for k, v in raw_warehouses.items()}

    # Normalise agents → {id: [x, y]}
    raw_agents = data["agents"]
    if isinstance(raw_agents, list):
        agents = {a["id"]: a["location"] for a in raw_agents}
    else:
        agents = {k: v for k, v in raw_agents.items()}

    # Packages — field name may be "warehouse" or "warehouse_id"
    packages = []
    for pkg in data["packages"]:
        warehouse_key = pkg.get("warehouse_id") or pkg.get("warehouse")
        packages.append({
            "id": pkg["id"],
            "warehouse_id": warehouse_key,
            "destination": pkg["destination"]
        })

    return warehouses, agents, packages


# ──────────────────────────────────────────────
# 3. AGENT-PACKAGE ASSIGNMENT
# ──────────────────────────────────────────────

def assign_packages_to_agents(packages: list, agents: dict, warehouses: dict) -> dict:
    """
    For each package, find the nearest agent to the package's warehouse.
    Nearest = smallest Euclidean distance (agent current location → warehouse).

    Assumption: assignment is done per-package independently (greedy).
    Ties are broken by agent ID (alphabetical order) for determinism.

    Returns: {agent_id: [package_dict, ...]}
    """
    # Start with a fresh position tracker (agents move as they deliver)
    # For assignment purposes only, we use the original starting positions.
    assignment = {agent_id: [] for agent_id in agents}

    for pkg in packages:
        warehouse_loc = warehouses[pkg["warehouse_id"]]

        # Compute distance from every agent (original position) to this warehouse
        distances = {
            agent_id: euclidean_distance(agents[agent_id], warehouse_loc)
            for agent_id in agents
        }

        # Pick the closest agent; break ties alphabetically
        nearest_agent = min(distances, key=lambda aid: (distances[aid], aid))
        assignment[nearest_agent].append(pkg)

    return assignment


# ──────────────────────────────────────────────
# 4. DELIVERY SIMULATION
# ──────────────────────────────────────────────

def simulate_deliveries(assignment: dict, agents: dict, warehouses: dict,
                         add_delays: bool = False) -> dict:
    """
    Simulate the delivery day for all agents.

    For each agent:
      - Start at their initial location.
      - For each assigned package (in assignment order):
          a. Travel from current position → warehouse
          b. Travel from warehouse → destination
          c. Update current position to destination
      - Accumulate total distance.

    Optional: add_delays=True adds a small random delay (0–5 min) per delivery
    to simulate real-world conditions (bonus feature).

    Returns: {agent_id: {"packages_delivered": int, "total_distance": float,
                          "efficiency": float, "route": [...]}}
    """
    results = {}

    for agent_id, pkgs in assignment.items():
        current_pos = list(agents[agent_id])  # mutable copy
        total_distance = 0.0
        route = [("START", current_pos[:])]  # track route for ASCII visualisation
        delays = []

        for pkg in pkgs:
            warehouse_loc = warehouses[pkg["warehouse_id"]]
            destination   = pkg["destination"]

            # Leg 1: agent → warehouse (pickup)
            leg1 = euclidean_distance(current_pos, warehouse_loc)
            total_distance += leg1
            route.append((f"Pickup {pkg['id']} @ {pkg['warehouse_id']}", warehouse_loc[:]))

            # Leg 2: warehouse → destination (delivery)
            leg2 = euclidean_distance(warehouse_loc, destination)
            total_distance += leg2
            route.append((f"Deliver {pkg['id']}", destination[:]))

            # Bonus: random delay
            if add_delays:
                delay = random.randint(0, 5)
                delays.append((pkg["id"], delay))

            # Agent's new position is the last destination
            current_pos = destination[:]

        packages_delivered = len(pkgs)
        # Efficiency = average distance per delivery (lower = better)
        efficiency = round(total_distance / packages_delivered, 2) if packages_delivered > 0 else 0.0

        results[agent_id] = {
            "packages_delivered": packages_delivered,
            "total_distance": round(total_distance, 2),
            "efficiency": efficiency,
            "route": route
        }

        if add_delays and delays:
            results[agent_id]["delays_minutes"] = delays

    return results


# ──────────────────────────────────────────────
# 5. REPORT GENERATION
# ──────────────────────────────────────────────

def generate_report(results: dict) -> dict:
    """
    Build the final report dict.
    Best agent = lowest efficiency score among agents who delivered ≥1 package.
    Tie-break: more packages delivered wins; further tie: alphabetical agent ID.
    """
    report = {}

    eligible = [
        aid for aid, r in results.items() if r["packages_delivered"] > 0
    ]

    if eligible:
        best_agent = min(
            eligible,
            key=lambda aid: (
                results[aid]["efficiency"],
                -results[aid]["packages_delivered"],  # more deliveries = better
                aid
            )
        )
    else:
        best_agent = None

    for agent_id, data in results.items():
        report[agent_id] = {
            "packages_delivered": data["packages_delivered"],
            "total_distance": data["total_distance"],
            "efficiency": data["efficiency"]
        }
        if "delays_minutes" in data:
            report[agent_id]["delays_minutes"] = data["delays_minutes"]

    report["best_agent"] = best_agent
    return report


def save_report(report: dict, output_path: str = "report.json") -> None:
    """Save the report dictionary to a JSON file."""
    with open(output_path, "w") as f:
        json.dump(report, f, indent=4)
    print(f"[✓] Report saved → {output_path}")


# ──────────────────────────────────────────────
# 6. BONUS A: Export top performer to CSV
# ──────────────────────────────────────────────

def export_top_performer_csv(report: dict, output_path: str = "top_performer.csv") -> None:
    """
    Bonus: Write the best agent's stats to a CSV file.
    """
    best = report.get("best_agent")
    if not best:
        print("[!] No best agent to export.")
        return

    agent_data = report[best]
    with open(output_path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["agent_id", "packages_delivered",
                                                "total_distance", "efficiency"])
        writer.writeheader()
        writer.writerow({
            "agent_id":          best,
            "packages_delivered": agent_data["packages_delivered"],
            "total_distance":    agent_data["total_distance"],
            "efficiency":        agent_data["efficiency"]
        })
    print(f"[✓] Top performer exported → {output_path}")


# ──────────────────────────────────────────────
# 7. BONUS B: ASCII route visualisation
# ──────────────────────────────────────────────

def visualize_routes_ascii(results: dict, grid_size: int = 20) -> None:
    """
    Bonus: Print a simple ASCII grid showing each agent's route.
    Grid is scaled so all coordinates fit within grid_size x grid_size.
    Each agent gets their own grid.
    """
    print("\n" + "=" * 50)
    print("  ASCII ROUTE VISUALISATION")
    print("=" * 50)

    for agent_id, data in results.items():
        route = data.get("route", [])
        if not route:
            continue

        all_points = [pos for (_, pos) in route]
        if not all_points:
            continue

        # Scale points to fit the grid
        max_x = max(p[0] for p in all_points) or 1
        max_y = max(p[1] for p in all_points) or 1

        def scale(point):
            return (
                int(point[0] / max_x * (grid_size - 1)),
                int(point[1] / max_y * (grid_size - 1))
            )

        # Build empty grid
        grid = [["." for _ in range(grid_size)] for _ in range(grid_size)]

        # Plot route with step numbers
        for step_idx, (label, pos) in enumerate(route):
            gx, gy = scale(pos)
            gy = grid_size - 1 - gy  # flip Y so origin is bottom-left
            marker = str(step_idx) if step_idx < 10 else "+"
            grid[gy][gx] = marker

        print(f"\n  Agent {agent_id} route ({len(route)-1} stops):")
        print("  " + "─" * (grid_size + 2))
        for row in grid:
            print("  |" + "".join(row) + "|")
        print("  " + "─" * (grid_size + 2))

        # Legend
        for step_idx, (label, pos) in enumerate(route):
            marker = str(step_idx) if step_idx < 10 else "+"
            print(f"    {marker} → {label} {pos}")


# ──────────────────────────────────────────────
# 8. BONUS C: New agent joining mid-day
# ──────────────────────────────────────────────

def add_mid_day_agent(new_agent_id: str, new_agent_location: list,
                       undelivered_packages: list, assignment: dict,
                       agents: dict, warehouses: dict) -> dict:
    """
    Bonus: Handle a new agent joining mid-day.
    The new agent takes over any undelivered packages that are now
    closer to them than to their currently assigned agent.

    Assumption: "undelivered" = packages not yet picked up (before simulation runs).
    In practice this would be called between assignment and simulation.
    """
    print(f"\n[+] New agent {new_agent_id} joined at {new_agent_location}!")
    agents[new_agent_id] = new_agent_location
    assignment[new_agent_id] = []

    reassigned_count = 0
    for agent_id in list(assignment.keys()):
        if agent_id == new_agent_id:
            continue
        remaining = []
        for pkg in assignment[agent_id]:
            # Only reassign if the new agent is closer to the warehouse
            warehouse_loc = warehouses[pkg["warehouse_id"]]
            dist_current = euclidean_distance(agents[agent_id], warehouse_loc)
            dist_new     = euclidean_distance(new_agent_location, warehouse_loc)
            if dist_new < dist_current:
                assignment[new_agent_id].append(pkg)
                reassigned_count += 1
                print(f"    ↪ Package {pkg['id']} reassigned from {agent_id} to {new_agent_id}")
            else:
                remaining.append(pkg)
        assignment[agent_id] = remaining

    print(f"    {reassigned_count} package(s) reassigned to {new_agent_id}.")
    return assignment


# ──────────────────────────────────────────────
# 9. MAIN RUNNER
# ──────────────────────────────────────────────

def run(input_file: str = "data.json",
        output_file: str = "report.json",
        add_delays: bool = False,
        show_ascii: bool = True,
        export_csv: bool = True,
        new_agent: dict = None) -> dict:
    """
    Full pipeline:
      1. Parse input JSON
      2. Assign packages to agents
      3. (Optional) Add mid-day agent
      4. Simulate deliveries
      5. Generate and save report
      6. (Bonus) ASCII visualisation
      7. (Bonus) Export top performer CSV

    Parameters
    ----------
    input_file  : Path to input JSON (default: data.json)
    output_file : Path to save report JSON (default: report.json)
    add_delays  : Whether to simulate random delivery delays
    show_ascii  : Whether to print ASCII route map
    export_csv  : Whether to export top performer to CSV
    new_agent   : Dict {"id": "A4", "location": [x, y]} for mid-day join bonus

    Returns the final report dict.
    """
    print(f"\n{'='*50}")
    print(f"  FastBox Delivery Simulator")
    print(f"  Input: {input_file}")
    print(f"{'='*50}\n")

    # Step 1: Parse
    warehouses, agents, packages = parse_input(input_file)
    print(f"[✓] Loaded {len(warehouses)} warehouses, {len(agents)} agents, {len(packages)} packages")

    # Step 2: Assign
    assignment = assign_packages_to_agents(packages, agents, warehouses)
    print("\n[✓] Package Assignment:")
    for aid, pkgs in assignment.items():
        pkg_ids = [p["id"] for p in pkgs]
        print(f"    {aid} → {pkg_ids if pkg_ids else '(no packages)'}")

    # Step 3 (Bonus): Mid-day agent join
    if new_agent:
        assignment = add_mid_day_agent(
            new_agent["id"], new_agent["location"],
            packages, assignment, agents, warehouses
        )

    # Step 4: Simulate
    results = simulate_deliveries(assignment, agents, warehouses, add_delays=add_delays)

    # Step 5: Report
    report = generate_report(results)
    save_report(report, output_file)

    # Pretty print to console
    print("\n[✓] Final Report:")
    for agent_id, stats in report.items():
        if agent_id == "best_agent":
            continue
        star = " ⭐ BEST" if agent_id == report["best_agent"] else ""
        print(f"    {agent_id}: delivered={stats['packages_delivered']}, "
              f"distance={stats['total_distance']:.2f}, "
              f"efficiency={stats['efficiency']:.2f}{star}")
    print(f"\n    Best Agent: {report['best_agent']}")

    # Step 6 (Bonus): ASCII visualisation
    if show_ascii:
        visualize_routes_ascii(results)

    # Step 7 (Bonus): CSV export
    if export_csv:
        export_top_performer_csv(report, output_file.replace(".json", "_top_performer.csv"))

    return report


# ──────────────────────────────────────────────
# ENTRY POINT
# ──────────────────────────────────────────────

if __name__ == "__main__":
    # Accept optional command-line argument for input file path
    input_path = sys.argv[1] if len(sys.argv) > 1 else "data.json"

    if not os.path.exists(input_path):
        print(f"[✗] Input file not found: {input_path}")
        print("    Usage: python delivery_system.py [path/to/data.json]")
        sys.exit(1)

    run(
        input_file=input_path,
        output_file="report.json",
        add_delays=True,       # Bonus: random delays
        show_ascii=True,       # Bonus: ASCII routes
        export_csv=True,       # Bonus: CSV export
        # Uncomment below to test mid-day agent bonus:
        # new_agent={"id": "A_NEW", "location": [50, 50]}
    )
