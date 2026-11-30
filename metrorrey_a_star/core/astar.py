"""Implementación del algoritmo de búsqueda A* para el Metro de Monterrey.

Modelado del grafo:
- Cada nodo (estado) es una tupla (station_id, line_id).
  Esto permite modelar con exactitud los costes de transbordo sin perder
  la propiedad de subestructura óptima.
- Función de coste acumulado g(n): tiempo total en minutos, integrando
  tiempo de recorrido por vía, tiempos de parada, transbordos y factores
  configurables por el usuario (hora punta, movilidad reducida, evitar transbordos).
- Función heurística h(n): distancia en línea recta (Haversine) hasta la
  estación destino dividida entre la velocidad heurística optimista (35 km/h).
  Es estrictamente admisible y consistente: h(n) <= coste_real(n, objetivo).
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from .data import (
    FACTOR_CURVATURA_VIA,
    LINE_SEQUENCES,
    LINES_META,
    STATIONS,
    SUBTERRANEAS,
    TIEMPO_PARADA_BASE_MIN,
    TRANSFERS,
    VELOCIDAD_COMERCIAL_KMH,
    VELOCIDAD_HEURISTICA_KMH,
    get_station_lines,
    haversine_km,
)

Node = Tuple[str, str]  # (station_id, line_id)


@dataclass
class SearchOptions:
    """Opciones que modifican los pesos de las aristas en g(n)."""
    rush_hour: bool = False          # Hora punta: mayor tiempo de parada y congestión
    reduced_mobility: bool = False   # Movilidad reducida: penaliza cambios de nivel en transbordos
    avoid_transfers: bool = False    # Preferencia por rutas con menos transbordos


@dataclass
class RouteStep:
    """Representa un paso o nodo dentro del trayecto óptimo encontrado."""
    station_id: str
    station_name: str
    line_id: str
    line_name: str
    line_color: str
    action: str  # "start", "ride", "transfer", "end"
    step_cost_min: float
    cumulative_min: float
    distance_km: float
    note: str = ""


@dataclass
class AStarResult:
    """Resultado completo de la búsqueda A*."""
    origin_id: str
    destination_id: str
    total_time_min: float
    total_distance_km: float
    num_stops: int
    num_transfers: int
    nodes_expanded: int
    steps: List[RouteStep] = field(default_factory=list)
    path_nodes: List[Node] = field(default_factory=list)
    used_lines: List[str] = field(default_factory=list)
    heuristic_initial_min: float = 0.0


def build_graph(options: SearchOptions) -> Dict[Node, List[Tuple[Node, float, float, str, str]]]:
    """Construye la lista de adyacencia del grafo ponderado.

    Cada arista saliente tiene el formato:
    (vecino, coste_min, distancia_km, tipo_accion, descripcion)
    """
    graph: Dict[Node, List[Tuple[Node, float, float, str, str]]] = {}

    def add_edge(u: Node, v: Node, cost_min: float, dist_km: float, kind: str, desc: str) -> None:
        graph.setdefault(u, []).append((v, cost_min, dist_km, kind, desc))

    # 1. Aristas entre estaciones consecutivas dentro de la misma línea
    dwell_min = TIEMPO_PARADA_BASE_MIN + (0.25 if options.rush_hour else 0.0)
    speed_kmh = VELOCIDAD_COMERCIAL_KMH * (0.90 if options.rush_hour else 1.0)

    for line_id, seq in LINE_SEQUENCES.items():
        for i in range(len(seq) - 1):
            s1, s2 = seq[i], seq[i + 1]
            st1, st2 = STATIONS[s1], STATIONS[s2]
            straight_km = haversine_km(st1["lat"], st1["lon"], st2["lat"], st2["lon"])
            track_km = straight_km * FACTOR_CURVATURA_VIA
            travel_min = (track_km / speed_kmh) * 60.0 + dwell_min

            add_edge((s1, line_id), (s2, line_id), travel_min, track_km, "ride", "")
            add_edge((s2, line_id), (s1, line_id), travel_min, track_km, "ride", "")

    # 2. Aristas de transbordo entre líneas en las 3 estaciones de correspondencia
    for (station_id, line_a, line_b), info in TRANSFERS.items():
        cost_min = info["base_min"]
        if options.rush_hour:
            cost_min += 1.5
        if options.reduced_mobility:
            cost_min += info["mobility_extra_min"]
        if options.avoid_transfers:
            cost_min += 8.0

        desc = info["desc"]
        add_edge((station_id, line_a), (station_id, line_b), cost_min, 0.0, "transfer", desc)
        add_edge((station_id, line_b), (station_id, line_a), cost_min, 0.0, "transfer", desc)

    return graph


def heuristic_min(station_id: str, goal_station_id: str) -> float:
    """Heurística h(n): tiempo mínimo optimista en línea recta (en minutos)."""
    if station_id == goal_station_id:
        return 0.0
    st1 = STATIONS[station_id]
    st2 = STATIONS[goal_station_id]
    dist_km = haversine_km(st1["lat"], st1["lon"], st2["lat"], st2["lon"])
    return (dist_km / VELOCIDAD_HEURISTICA_KMH) * 60.0


def find_optimal_route(
    origin_id: str,
    destination_id: str,
    options: Optional[SearchOptions] = None,
    use_heuristic: bool = True,
) -> AStarResult:
    """Ejecuta el algoritmo A* entre origin_id y destination_id.

    El parámetro `use_heuristic=False` convierte el algoritmo en Dijkstra (h(n)=0),
    útil para pruebas unitarias y comparativas de nodos expandidos en la memoria.
    """
    if origin_id not in STATIONS:
        raise ValueError(f"Estación de origen no válida: {origin_id}")
    if destination_id not in STATIONS:
        raise ValueError(f"Estación de destino no válida: {destination_id}")

    options = options or SearchOptions()
    h0 = heuristic_min(origin_id, destination_id) if use_heuristic else 0.0

    # Caso trivial: origen y destino son la misma estación
    if origin_id == destination_id:
        line_id = get_station_lines(origin_id)[0]
        meta = LINES_META[line_id]
        step = RouteStep(
            station_id=origin_id,
            station_name=STATIONS[origin_id]["name"],
            line_id=line_id,
            line_name=meta["name"],
            line_color=meta["color"],
            action="start",
            step_cost_min=0.0,
            cumulative_min=0.0,
            distance_km=0.0,
            note="Origen y destino coinciden.",
        )
        return AStarResult(
            origin_id=origin_id,
            destination_id=destination_id,
            total_time_min=0.0,
            total_distance_km=0.0,
            num_stops=0,
            num_transfers=0,
            nodes_expanded=1,
            steps=[step],
            path_nodes=[(origin_id, line_id)],
            used_lines=[line_id],
            heuristic_initial_min=0.0,
        )

    graph = build_graph(options)

    # Cola de prioridad: (f(n), g(n), nodo)
    open_heap: List[Tuple[float, float, Node]] = []
    g_score: Dict[Node, float] = {}
    came_from: Dict[Node, Tuple[Node, float, float, str, str]] = {}
    closed_set = set()

    # Inicialización con todas las líneas disponibles en la estación de origen
    for line_id in get_station_lines(origin_id):
        start_node: Node = (origin_id, line_id)
        g_score[start_node] = 0.0
        heapq.heappush(open_heap, (h0, 0.0, start_node))

    nodes_expanded = 0
    goal_node: Optional[Node] = None

    while open_heap:
        f_curr, g_curr, current = heapq.heappop(open_heap)

        if current in closed_set:
            continue
        closed_set.add(current)
        nodes_expanded += 1

        curr_station, _ = current
        if curr_station == destination_id:
            goal_node = current
            break

        for neighbor, edge_cost, edge_dist, kind, desc in graph.get(current, []):
            if neighbor in closed_set:
                continue

            tentative_g = g_curr + edge_cost
            if tentative_g < g_score.get(neighbor, float("inf")):
                g_score[neighbor] = tentative_g
                came_from[neighbor] = (current, edge_cost, edge_dist, kind, desc)
                h_val = heuristic_min(neighbor[0], destination_id) if use_heuristic else 0.0
                heapq.heappush(open_heap, (tentative_g + h_val, tentative_g, neighbor))

    if goal_node is None:
        raise RuntimeError(f"No se encontró ruta entre {origin_id} y {destination_id}.")

    # Reconstrucción del camino desde goal_node hasta el inicio
    raw_chain: List[Tuple[Node, float, float, str, str]] = []
    node = goal_node
    while node in came_from:
        prev_node, edge_cost, edge_dist, kind, desc = came_from[node]
        raw_chain.append((node, edge_cost, edge_dist, kind, desc))
        node = prev_node
    start_node_used = node
    raw_chain.reverse()

    steps: List[RouteStep] = []
    path_nodes: List[Node] = [start_node_used]
    used_lines: List[str] = [start_node_used[1]]

    start_meta = LINES_META[start_node_used[1]]
    steps.append(
        RouteStep(
            station_id=start_node_used[0],
            station_name=STATIONS[start_node_used[0]]["name"],
            line_id=start_node_used[1],
            line_name=start_meta["name"],
            line_color=start_meta["color"],
            action="start",
            step_cost_min=0.0,
            cumulative_min=0.0,
            distance_km=0.0,
            note="Estación subterránea" if start_node_used[0] in SUBTERRANEAS else "Estación elevada/superficial",
        )
    )

    cumulative_min = 0.0
    total_distance_km = 0.0
    num_stops = 0
    num_transfers = 0

    for idx, (curr_node, edge_cost, edge_dist, kind, desc) in enumerate(raw_chain):
        cumulative_min += edge_cost
        total_distance_km += edge_dist
        path_nodes.append(curr_node)

        st_id, ln_id = curr_node
        if ln_id not in used_lines:
            used_lines.append(ln_id)

        meta = LINES_META[ln_id]
        if kind == "transfer":
            num_transfers += 1
            action = "transfer"
            note = f"Transbordo a {meta['name']}. {desc}"
        else:
            num_stops += 1
            action = "end" if idx == len(raw_chain) - 1 else "ride"
            note = "Llegada al destino" if action == "end" else ""

        steps.append(
            RouteStep(
                station_id=st_id,
                station_name=STATIONS[st_id]["name"],
                line_id=ln_id,
                line_name=meta["name"],
                line_color=meta["color"],
                action=action,
                step_cost_min=round(edge_cost, 2),
                cumulative_min=round(cumulative_min, 2),
                distance_km=round(edge_dist, 2),
                note=note,
            )
        )

    return AStarResult(
        origin_id=origin_id,
        destination_id=destination_id,
        total_time_min=round(cumulative_min, 2),
        total_distance_km=round(total_distance_km, 2),
        num_stops=num_stops,
        num_transfers=num_transfers,
        nodes_expanded=nodes_expanded,
        steps=steps,
        path_nodes=path_nodes,
        used_lines=used_lines,
        heuristic_initial_min=round(h0, 2),
    )
