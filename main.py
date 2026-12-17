import json
import os
import sys

from simulator import Circuit


def main():
    """Solve the selected circuit, print its results, and write its schematic."""
    # =============================================================================
    # LOAD CIRCUIT AND SOLVE
    # =============================================================================
    project_dir = os.path.dirname(os.path.abspath(__file__))
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        project_dir, "circuits", "voltage_divider.json"
    )
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, json.JSONDecodeError) as error:
        print(f"Cannot load circuit file {path!r}: {error}", file=sys.stderr)
        return 2

    try:
        if not isinstance(data, dict) or "components" not in data:
            raise ValueError("circuit file must contain a 'components' list")
        voltages, results = Circuit(data["components"]).solve()
    except (TypeError, ValueError, KeyError) as error:
        print(f"Invalid circuit: {error}", file=sys.stderr)
        return 2
    print(f"Circuit: {data.get('name', path)}\n")

    # =============================================================================
    # REPORT SOLUTION
    # =============================================================================
    print("Node voltages")
    print("-" * 22)
    for node, v in sorted(voltages.items()):
        print(f"  node {node:<4} {v:>9.4f} V")

    print("\nComponents")
    print("-" * 58)
    print(f"  {'name':<6}{'type':<16}{'V (V)':>9}{'I (mA)':>11}{'P (mW)':>11}")
    for name, kind, v, i, p in results:
        print(f"  {name:<6}{kind:<16}{v:>9.4f}{i * 1000:>11.4f}{p * 1000:>11.4f}")

    total = sum(p for _, k, _, _, p in results if k == "voltage_source")
    print(f"\nTotal power supplied: {total * 1000:.4f} mW")

    # =============================================================================
    # WRITE CIRCUIT SCHEMATIC
    # =============================================================================
    from simulator.render import render

    # Relative output paths use the project directory so runs from elsewhere stay predictable.
    out_dir = os.environ.get("OUTPUT_DIR", os.path.join(project_dir, "output"))
    if not os.path.isabs(out_dir):
        out_dir = os.path.join(project_dir, out_dir)
    os.makedirs(out_dir, exist_ok=True)
    base = os.path.splitext(os.path.basename(path))[0]
    diagram = render(
        data["components"],
        results,
        voltages,
        data.get("name", base),
        os.path.join(out_dir, base),
    )
    print(f"\nSimulation diagram written to:\n  {diagram}")


if __name__ == "__main__":
    raise SystemExit(main())
