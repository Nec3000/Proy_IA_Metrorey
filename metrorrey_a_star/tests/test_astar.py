"""Pruebas unitarias para verificar el algoritmo A* y la admisibilidad de h(n)."""

import unittest

from core.astar import SearchOptions, find_optimal_route, heuristic_min
from core.data import STATIONS


class TestMetrorreyAStar(unittest.TestCase):
    def test_same_station(self):
        res = find_optimal_route("cuauhtemoc", "cuauhtemoc")
        self.assertEqual(res.total_time_min, 0.0)
        self.assertEqual(res.num_stops, 0)
        self.assertEqual(res.num_transfers, 0)

    def test_single_line_no_transfer(self):
        res = find_optimal_route("talleres", "mitras")
        self.assertEqual(res.num_transfers, 0)
        self.assertEqual(res.num_stops, 6)
        self.assertEqual(res.used_lines, ["L1"])

    def test_transfer_route(self):
        res = find_optimal_route("sendero", "hospital_metropolitano")
        self.assertGreaterEqual(res.num_transfers, 1)
        self.assertGreater(res.total_time_min, 0)

    def test_astar_matches_dijkstra_and_admissibility(self):
        """Comprueba que A* obtiene el mismo coste óptimo que Dijkstra (h=0)
        y que h(n) nunca sobreestima el coste real (admisibilidad)."""
        sample_pairs = [
            ("talleres", "exposicion"),
            ("talleres", "hospital_metropolitano"),
            ("sendero", "exposicion"),
            ("universidad", "santa_lucia"),
            ("mitras", "padre_mier"),
            ("alameda", "los_angeles"),
        ]
        for origin, dest in sample_pairs:
            res_astar = find_optimal_route(origin, dest, use_heuristic=True)
            res_dijkstra = find_optimal_route(origin, dest, use_heuristic=False)
            self.assertAlmostEqual(
                res_astar.total_time_min,
                res_dijkstra.total_time_min,
                places=2,
                msg=f"Discrepancia entre A* y Dijkstra en {origin} -> {dest}",
            )
            self.assertLessEqual(
                heuristic_min(origin, dest),
                res_dijkstra.total_time_min + 1e-6,
                msg=f"Heurística no admisible en {origin} -> {dest}",
            )
            self.assertLessEqual(res_astar.nodes_expanded, res_dijkstra.nodes_expanded)

    def test_options_affect_cost(self):
        base = find_optimal_route("talleres", "hospital_metropolitano", SearchOptions())
        rush = find_optimal_route(
            "talleres", "hospital_metropolitano", SearchOptions(rush_hour=True)
        )
        mobility = find_optimal_route(
            "talleres", "hospital_metropolitano", SearchOptions(reduced_mobility=True)
        )
        self.assertGreater(rush.total_time_min, base.total_time_min)
        self.assertGreater(mobility.total_time_min, base.total_time_min)

    def test_all_pairs_connected(self):
        """Verifica que la red es completamente conexa desde una estación central."""
        for sid in STATIONS:
            res = find_optimal_route("cuauhtemoc", sid)
            self.assertEqual(res.destination_id, sid)


if __name__ == "__main__":
    unittest.main()
