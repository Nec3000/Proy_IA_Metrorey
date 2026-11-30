"""Aplicación web sencilla con Flask para el cálculo de rutas en Metrorrey (A*)."""

from __future__ import annotations

from typing import Dict, List, Set, Tuple

from flask import Flask, render_template, request

from core.astar import AStarResult, SearchOptions, find_optimal_route
from core.data import (
    LINE_SEQUENCES,
    LINES_META,
    STATIONS,
    SUBTERRANEAS,
    get_all_stations_sorted,
    get_station_lines,
)

app = Flask(__name__)


def build_svg_data(result: AStarResult | None) -> Dict:
    """Prepara segmentos y nodos para dibujar el plano esquemático en SVG."""
    active_edges: Set[Tuple[str, str, str]] = set()
    active_stations: Set[str] = set()
    transfer_stations: Set[str] = set()

    if result:
        for st_id, _ in result.path_nodes:
            active_stations.add(st_id)
        for i in range(len(result.path_nodes) - 1):
            (s1, l1) = result.path_nodes[i]
            (s2, l2) = result.path_nodes[i + 1]
            if l1 == l2:
                active_edges.add((s1, s2, l1))
                active_edges.add((s2, s1, l1))
            else:
                transfer_stations.add(s1)

    segments: List[Dict] = []
    for line_id, seq in LINE_SEQUENCES.items():
        color = LINES_META[line_id]["color"]
        for i in range(len(seq) - 1):
            s1, s2 = seq[i], seq[i + 1]
            st1, st2 = STATIONS[s1], STATIONS[s2]
            is_active = (s1, s2, line_id) in active_edges
            segments.append({
                "x1": st1["svg_x"],
                "y1": st1["svg_y"],
                "x2": st2["svg_x"],
                "y2": st2["svg_y"],
                "color": color,
                "active": is_active,
            })

    nodes: List[Dict] = []
    for sid, info in STATIONS.items():
        lines = get_station_lines(sid)
        is_transfer_station = len(lines) > 1
        color = "#111827" if is_transfer_station else LINES_META[lines[0]]["color"]

        pos = info["label_pos"]
        dx, dy, anchor = 10, 4, "start"
        if pos == "left":
            dx, dy, anchor = -10, 4, "end"
        elif pos == "right":
            dx, dy, anchor = 10, 4, "start"
        elif pos == "top":
            dx, dy, anchor = 0, -11, "middle"
        elif pos == "bottom":
            dx, dy, anchor = 0, 17, "middle"
        elif pos == "top-right":
            dx, dy, anchor = 9, -9, "start"
        elif pos == "bottom-right":
            dx, dy, anchor = 9, 15, "start"

        nodes.append({
            "id": sid,
            "name": info["name"],
            "x": info["svg_x"],
            "y": info["svg_y"],
            "color": color,
            "is_transfer_station": is_transfer_station,
            "is_underground": sid in SUBTERRANEAS,
            "active": sid in active_stations,
            "is_origin": result is not None and sid == result.origin_id,
            "is_destination": result is not None and sid == result.destination_id,
            "used_transfer": sid in transfer_stations,
            "label_x": info["svg_x"] + dx,
            "label_y": info["svg_y"] + dy,
            "anchor": anchor,
        })

    return {
        "segments": segments,
        "nodes": nodes,
        "has_route": result is not None,
    }


@app.route("/", methods=["GET", "POST"])
def index():
    stations = get_all_stations_sorted()
    origin_id = "talleres"
    destination_id = "hospital_metropolitano"
    options = SearchOptions()
    result: AStarResult | None = None
    error: str | None = None

    if request.method == "POST":
        origin_id = request.form.get("origin", "").strip()
        destination_id = request.form.get("destination", "").strip()
        options = SearchOptions(
            rush_hour=request.form.get("rush_hour") == "on",
            reduced_mobility=request.form.get("reduced_mobility") == "on",
            avoid_transfers=request.form.get("avoid_transfers") == "on",
        )
        try:
            result = find_optimal_route(origin_id, destination_id, options)
        except (ValueError, RuntimeError) as exc:
            error = str(exc)

    svg_data = build_svg_data(result)

    return render_template(
        "index.html",
        stations=stations,
        lines_meta=LINES_META,
        origin_id=origin_id,
        destination_id=destination_id,
        options=options,
        result=result,
        error=error,
        svg_data=svg_data,
    )


if __name__ == "__main__":
    app.run(debug=True, host="127.0.0.1", port=5000)
