import math
import os
import tempfile
import unittest

from simulator import Circuit
from simulator.render import render


class CircuitTests(unittest.TestCase):
    def test_voltage_divider_solution(self):
        circuit = Circuit([
            {"type": "voltage_source", "name": "V1", "nodes": ["1", "0"], "value": 9},
            {"type": "resistor", "name": "R1", "nodes": ["1", "2"], "value": 1000},
            {"type": "resistor", "name": "R2", "nodes": ["2", "0"], "value": 2000},
        ])
        voltages, _ = circuit.solve()
        self.assertAlmostEqual(voltages["2"], 6)

    def test_large_resistances_are_not_rejected_by_absolute_threshold(self):
        circuit = Circuit([
            {"type": "voltage_source", "name": "V1", "nodes": ["1", "0"], "value": 9},
            {"type": "resistor", "name": "R1", "nodes": ["1", "2"], "value": 10e12},
            {"type": "resistor", "name": "R2", "nodes": ["2", "0"], "value": 10e12},
        ])
        voltages, _ = circuit.solve()
        self.assertTrue(math.isfinite(voltages["2"]))
        self.assertAlmostEqual(voltages["2"], 4.5)

    def test_invalid_component_inputs_are_rejected(self):
        base = {"type": "resistor", "name": "R1", "nodes": ["1", "0"], "value": 10}
        for update, message in (({"type": "capacitor"}, "unsupported"),
                                ({"value": float("nan")}, "finite"),
                                ({"value": "10"}, "finite"),
                                ({"nodes": [1, "0"]}, "string")):
            with self.subTest(update=update), self.assertRaisesRegex(ValueError, message):
                Circuit([{**base, **update}])

    def test_duplicate_names_are_rejected(self):
        component = {"type": "resistor", "name": "R1", "nodes": ["1", "0"], "value": 10}
        with self.assertRaisesRegex(ValueError, "duplicate"):
            Circuit([component, {**component, "nodes": ["2", "0"]}])

    def test_svg_centers_symbol_and_marks_source_polarity(self):
        component = {"type": "voltage_source", "name": "V1", "nodes": ["1", "0"], "value": 9}
        with tempfile.TemporaryDirectory() as directory:
            path = render([component], [("V1", "voltage_source", 9, 0, 0)],
                          {"0": 0, "1": 9}, "test", os.path.join(directory, "circuit"))
            with open(path, encoding="utf-8") as source:
                svg = source.read()
        self.assertIn('r="25"', svg)
        self.assertIn(">+</text>", svg)
        self.assertIn(">−</text>", svg)


if __name__ == "__main__":
    unittest.main()
