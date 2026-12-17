"""Solve DC resistor circuits with ideal voltage sources using MNA."""

import math

GROUND = "0"


def _gauss_solve(A, b):
    """Solve a linear system with partial pivoting; reject singular matrices."""
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for col in range(n):
        pivot = max(range(col, n), key=lambda r: abs(M[r][col]))
        row_scale = max((abs(value) for value in M[pivot][:-1]), default=0.0)
        if row_scale == 0 or abs(M[pivot][col]) <= math.ulp(1.0) * n * row_scale:
            raise ValueError(
                "Circuit is unsolvable (floating node, short circuit, "
                "or missing ground node '0')."
            )
        M[col], M[pivot] = M[pivot], M[col]
        for r in range(col + 1, n):
            f = M[r][col] / M[col][col]
            for c in range(col, n + 1):
                M[r][c] -= f * M[col][c]
    x = [0.0] * n
    for i in range(n - 1, -1, -1):
        s = sum(M[i][j] * x[j] for j in range(i + 1, n))
        x[i] = (M[i][n] - s) / M[i][i]
    return x


class Circuit:
    """
    components: list of dicts, e.g.
      {"type": "voltage_source", "name": "V1", "nodes": ["1", "0"], "value": 9}
      {"type": "resistor",       "name": "R1", "nodes": ["1", "2"], "value": 1000}
    The first node of a source is its + terminal. Node "0" is ground.
    """

    def __init__(self, components):
        if not isinstance(components, list) or not components:
            raise ValueError("components must be a non-empty list")
        names = set()
        for index, component in enumerate(components):
            label = f"component {index + 1}"
            if not isinstance(component, dict):
                raise ValueError(f"{label} must be an object")
            kind, name = component.get("type"), component.get("name")
            nodes, value = component.get("nodes"), component.get("value")
            label = name if isinstance(name, str) and name else label
            if kind not in {"resistor", "voltage_source"}:
                raise ValueError(f"{label}: unsupported type {kind!r}")
            if not isinstance(name, str) or not name.strip():
                raise ValueError(f"{label}: name must be a non-empty string")
            if name in names:
                raise ValueError(f"duplicate component name {name!r}")
            names.add(name)
            if not isinstance(nodes, list) or len(nodes) != 2 or any(not isinstance(node, str) for node in nodes):
                raise ValueError(f"{label}: nodes must be two string identifiers")
            if nodes[0] == nodes[1]:
                raise ValueError(f"{label}: terminals must use different nodes")
            if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value):
                raise ValueError(f"{label}: value must be a finite number")
            if kind == "resistor" and value <= 0:
                raise ValueError(f"{label}: resistance must be > 0")
        self.components = components

    def solve(self):
        """Return node voltages and per-component voltage, current, and power."""
        comps = self.components

        # =============================================================================
        # BUILD THE MODIFIED NODAL ANALYSIS SYSTEM
        # =============================================================================
        # Keep node identifiers as strings because circuit files use labels such as "0" and "1".
        nodes = sorted(
            {n for c in comps for n in c["nodes"]} - {GROUND}
        )
        idx = {n: i for i, n in enumerate(nodes)}
        sources = [c for c in comps if c["type"] == "voltage_source"]

        size = len(nodes) + len(sources)
        A = [[0.0] * size for _ in range(size)]
        b = [0.0] * size

        # ---------------------------------------------------------------------------
        # Stamp resistor conductances into the nodal matrix
        # ---------------------------------------------------------------------------
        for c in comps:
            if c["type"] != "resistor":
                continue
            g = 1.0 / c["value"]
            n1, n2 = c["nodes"]
            for x, y, sign in ((n1, n1, 1), (n2, n2, 1), (n1, n2, -1), (n2, n1, -1)):
                if x in idx and y in idx:
                    A[idx[x]][idx[y]] += sign * g

        # ---------------------------------------------------------------------------
        # Add ideal voltage-source constraints and current variables
        # ---------------------------------------------------------------------------
        for k, c in enumerate(sources):
            row = len(nodes) + k
            p, n = c["nodes"]
            if p in idx:
                A[idx[p]][row] += 1
                A[row][idx[p]] += 1
            if n in idx:
                A[idx[n]][row] -= 1
                A[row][idx[n]] -= 1
            b[row] = c["value"]

        # =============================================================================
        # SOLVE NODE VOLTAGES AND SOURCE CURRENTS
        # =============================================================================
        x = _gauss_solve(A, b)

        voltages = {GROUND: 0.0}
        voltages.update({n: x[idx[n]] for n in nodes})

        # =============================================================================
        # CALCULATE COMPONENT MEASUREMENTS
        # =============================================================================
        results = []
        for c in comps:
            n1, n2 = c["nodes"]
            if c["type"] == "resistor":
                v = voltages[n1] - voltages[n2]
                i = v / c["value"]
                results.append((c["name"], c["type"], v, i, v * i))
            elif c["type"] == "voltage_source":
                k = sources.index(c)
                # This sign convention reports source current as current delivered.
                i = -x[len(nodes) + k]
                results.append((c["name"], c["type"], c["value"], i, c["value"] * i))
        return voltages, results
