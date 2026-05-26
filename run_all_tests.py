"""
run_all_tests.py
----------------
Batch runner: executes delivery_system.run() on all provided test cases
and prints a summary table.
"""

import os
import json
from delivery_system import parse_input, assign_packages_to_agents, simulate_deliveries, generate_report

TEST_CASES_DIR = os.path.join(os.path.dirname(__file__), "test_cases")
BASE_CASE      = os.path.join(os.path.dirname(__file__), "data.json")


def run_single(input_file: str) -> dict:
    """Run the pipeline silently and return the report."""
    warehouses, agents, packages = parse_input(input_file)
    assignment = assign_packages_to_agents(packages, agents, warehouses)
    results    = simulate_deliveries(assignment, agents, warehouses, add_delays=False)
    report     = generate_report(results)
    return report, len(packages), len(agents)


def print_summary(label: str, report: dict, n_packages: int, n_agents: int):
    total_delivered = sum(
        v["packages_delivered"] for k, v in report.items() if k != "best_agent"
    )
    status = "✅ ALL DELIVERED" if total_delivered == n_packages else f"⚠️  {total_delivered}/{n_packages}"
    print(f"  {label:<30} agents={n_agents}  packages={n_packages}  "
          f"best={report['best_agent']:<5}  {status}")


if __name__ == "__main__":
    print("\n" + "=" * 75)
    print("  FastBox — Batch Test Runner")
    print("=" * 75)

    # Base case
    if os.path.exists(BASE_CASE):
        report, n_pkg, n_ag = run_single(BASE_CASE)
        print_summary("base_case.json", report, n_pkg, n_ag)

    # Test cases 1–10
    for i in range(1, 11):
        tc_path = os.path.join(TEST_CASES_DIR, f"test_case_{i}.json")
        if os.path.exists(tc_path):
            report, n_pkg, n_ag = run_single(tc_path)
            print_summary(f"test_case_{i}.json", report, n_pkg, n_ag)
        else:
            print(f"  test_case_{i}.json — NOT FOUND (skipped)")

    print("=" * 75)
    print("  Done.\n")
