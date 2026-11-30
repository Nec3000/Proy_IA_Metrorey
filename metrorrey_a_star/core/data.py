"""Datos de la red de Metrorrey (Líneas 1, 2 y 3).

Incluye:
- Estaciones exactas contempladas en el plano oficial de la práctica.
- Coordenadas geográficas aproximadas (lat, lon) en Monterrey, Nuevo León,
  utilizadas para calcular distancias reales (Haversine) y la heurística h(n).
- Coordenadas esquemáticas (x, y) para renderizar el plano SVG en el frontend.
- Información de transbordos y si la estación es subterránea.
"""

from __future__ import annotations

import math
from typing import Dict, List, Tuple

# Velocidades de referencia de Metrorrey (km/h)
VELOCIDAD_COMERCIAL_KMH = 30.0
VELOCIDAD_HEURISTICA_KMH = 35.0  # > velocidad comercial para garantizar admisibilidad de h(n)
FACTOR_CURVATURA_VIA = 1.08      # La vía real siempre es >= distancia en línea recta
TIEMPO_PARADA_BASE_MIN = 0.40    # 24 segundos de parada por estación

LINES_META: Dict[str, Dict[str, str]] = {
    "L1": {"name": "Línea 1", "color": "#eab308", "text_color": "#1f2937"},
    "L2": {"name": "Línea 2", "color": "#16a34a", "text_color": "#ffffff"},
    "L3": {"name": "Línea 3", "color": "#dc2626", "text_color": "#ffffff"},
}

# Estaciones subterráneas según la leyenda del mapa oficial
SUBTERRANEAS = {
    "regina",
    "gral_anaya",
    "cuauhtemoc",
    "alameda",
    "fundadores",
    "padre_mier",
    "gral_zaragoza",
}

# Diccionario de estaciones: id -> datos
# Coordenadas GPS reales aproximadas + coordenadas SVG (viewBox 0 0 920 560)
STATIONS: Dict[str, Dict] = {
    # --- LÍNEA 1 (Talleres -> Exposición) ---
    "talleres": {
        "name": "Talleres",
        "lat": 25.7538, "lon": -100.3653,
        "svg_x": 115, "svg_y": 145, "label_pos": "right",
    },
    "san_bernabe": {
        "name": "San Bernabé",
        "lat": 25.7484, "lon": -100.3616,
        "svg_x": 150, "svg_y": 175, "label_pos": "right",
    },
    "unidad_modelo": {
        "name": "Unidad Modelo",
        "lat": 25.7418, "lon": -100.3550,
        "svg_x": 185, "svg_y": 205, "label_pos": "right",
    },
    "aztlan": {
        "name": "Aztlán",
        "lat": 25.7321, "lon": -100.3474,
        "svg_x": 220, "svg_y": 235, "label_pos": "right",
    },
    "penitenciaria": {
        "name": "Penitenciaría",
        "lat": 25.7234, "lon": -100.3426,
        "svg_x": 265, "svg_y": 265, "label_pos": "left",
    },
    "alfonso_reyes": {
        "name": "Alfonso Reyes",
        "lat": 25.7161, "lon": -100.3425,
        "svg_x": 265, "svg_y": 300, "label_pos": "left",
    },
    "mitras": {
        "name": "Mitras",
        "lat": 25.7056, "lon": -100.3424,
        "svg_x": 265, "svg_y": 335, "label_pos": "left",
    },
    "simon_bolivar": {
        "name": "Simón Bolívar",
        "lat": 25.6987, "lon": -100.3432,
        "svg_x": 265, "svg_y": 370, "label_pos": "left",
    },
    "hospital": {
        "name": "Hospital",
        "lat": 25.6919, "lon": -100.3442,
        "svg_x": 265, "svg_y": 405, "label_pos": "left",
    },
    "edison": {
        "name": "Edison",
        "lat": 25.6869, "lon": -100.3336,
        "svg_x": 325, "svg_y": 405, "label_pos": "bottom",
    },
    "central": {
        "name": "Central",
        "lat": 25.6869, "lon": -100.3245,
        "svg_x": 385, "svg_y": 405, "label_pos": "bottom",
    },
    "cuauhtemoc": {
        "name": "Cuauhtémoc",
        "lat": 25.6861, "lon": -100.3170,
        "svg_x": 450, "svg_y": 405, "label_pos": "top-right",
    },
    "del_golfo": {
        "name": "Del Golfo",
        "lat": 25.6851, "lon": -100.3065,
        "svg_x": 515, "svg_y": 405, "label_pos": "top",
    },
    "felix_u_gomez": {
        "name": "Félix U. Gómez",
        "lat": 25.6838, "lon": -100.2968,
        "svg_x": 580, "svg_y": 405, "label_pos": "bottom-right",
    },
    "parque_fundidora": {
        "name": "Parque Fundidora",
        "lat": 25.6836, "lon": -100.2881,
        "svg_x": 640, "svg_y": 430, "label_pos": "top-right",
    },
    "y_griega": {
        "name": "Y Griega",
        "lat": 25.6834, "lon": -100.2793,
        "svg_x": 695, "svg_y": 455, "label_pos": "bottom",
    },
    "eloy_cavazos": {
        "name": "Eloy Cavazos",
        "lat": 25.6800, "lon": -100.2643,
        "svg_x": 755, "svg_y": 465, "label_pos": "bottom",
    },
    "lerdo_de_tejada": {
        "name": "Lerdo de Tejeda",
        "lat": 25.6797, "lon": -100.2528,
        "svg_x": 810, "svg_y": 470, "label_pos": "bottom",
    },
    "exposicion": {
        "name": "Exposición",
        "lat": 25.6795, "lon": -100.2456,
        "svg_x": 865, "svg_y": 475, "label_pos": "top",
    },

    # --- LÍNEA 2 (Sendero -> General Ignacio Zaragoza) ---
    "sendero": {
        "name": "Sendero",
        "lat": 25.7687, "lon": -100.2929,
        "svg_x": 555, "svg_y": 55, "label_pos": "left",
    },
    "santiago_tapia": {
        "name": "Santiago Tapia",
        "lat": 25.7591, "lon": -100.2958,
        "svg_x": 545, "svg_y": 95, "label_pos": "left",
    },
    "san_nicolas": {
        "name": "San Nicolás",
        "lat": 25.7524, "lon": -100.2981,
        "svg_x": 535, "svg_y": 135, "label_pos": "left",
    },
    "anahuac": {
        "name": "Anáhuac",
        "lat": 25.7402, "lon": -100.3025,
        "svg_x": 520, "svg_y": 175, "label_pos": "left",
    },
    "universidad": {
        "name": "Universidad",
        "lat": 25.7245, "lon": -100.3084,
        "svg_x": 505, "svg_y": 215, "label_pos": "left",
    },
    "ninos_heroes": {
        "name": "Niños Héroes",
        "lat": 25.7172, "lon": -100.3111,
        "svg_x": 490, "svg_y": 255, "label_pos": "left",
    },
    "regina": {
        "name": "Regina",
        "lat": 25.7080, "lon": -100.3143,
        "svg_x": 475, "svg_y": 295, "label_pos": "left",
    },
    "gral_anaya": {
        "name": "General Anaya",
        "lat": 25.6970, "lon": -100.3168,
        "svg_x": 462, "svg_y": 345, "label_pos": "left",
    },
    "alameda": {
        "name": "Alameda",
        "lat": 25.6769, "lon": -100.3183,
        "svg_x": 445, "svg_y": 445, "label_pos": "right",
    },
    "fundadores": {
        "name": "Fundadores",
        "lat": 25.6727, "lon": -100.3198,
        "svg_x": 445, "svg_y": 480, "label_pos": "left",
    },
    "padre_mier": {
        "name": "Padre Mier",
        "lat": 25.6691, "lon": -100.3156,
        "svg_x": 468, "svg_y": 512, "label_pos": "left",
    },
    "gral_zaragoza": {
        "name": "General Ignacio Zaragoza",
        "lat": 25.6678, "lon": -100.3104,
        "svg_x": 515, "svg_y": 512, "label_pos": "bottom",
    },

    # --- LÍNEA 3 (General Ignacio Zaragoza -> Hospital Metropolitano) ---
    "santa_lucia": {
        "name": "Santa Lucía",
        "lat": 25.6704, "lon": -100.3036,
        "svg_x": 545, "svg_y": 482, "label_pos": "right",
    },
    "col_obrera": {
        "name": "Col. Obrera",
        "lat": 25.6761, "lon": -100.2974,
        "svg_x": 565, "svg_y": 445, "label_pos": "left",
    },
    "metalurgicos": {
        "name": "Metalúrgicos",
        "lat": 25.6897, "lon": -100.2966,
        "svg_x": 605, "svg_y": 360, "label_pos": "right",
    },
    "col_moderna": {
        "name": "Col. Moderna",
        "lat": 25.6962, "lon": -100.2966,
        "svg_x": 635, "svg_y": 320, "label_pos": "right",
    },
    "ruiz_cortines": {
        "name": "Ruiz Cortines",
        "lat": 25.7031, "lon": -100.2952,
        "svg_x": 670, "svg_y": 285, "label_pos": "right",
    },
    "los_angeles": {
        "name": "Los Ángeles",
        "lat": 25.7099, "lon": -100.2869,
        "svg_x": 705, "svg_y": 250, "label_pos": "right",
    },
    "hospital_metropolitano": {
        "name": "Hospital Metropolitano",
        "lat": 25.7145, "lon": -100.2739,
        "svg_x": 745, "svg_y": 215, "label_pos": "right",
    },
}

# Secuencia ordenada de estaciones por línea
LINE_SEQUENCES: Dict[str, List[str]] = {
    "L1": [
        "talleres", "san_bernabe", "unidad_modelo", "aztlan", "penitenciaria",
        "alfonso_reyes", "mitras", "simon_bolivar", "hospital", "edison",
        "central", "cuauhtemoc", "del_golfo", "felix_u_gomez",
        "parque_fundidora", "y_griega", "eloy_cavazos", "lerdo_de_tejada",
        "exposicion",
    ],
    "L2": [
        "sendero", "santiago_tapia", "san_nicolas", "anahuac", "universidad",
        "ninos_heroes", "regina", "gral_anaya", "cuauhtemoc", "alameda",
        "fundadores", "padre_mier", "gral_zaragoza",
    ],
    "L3": [
        "gral_zaragoza", "santa_lucia", "col_obrera", "felix_u_gomez",
        "metalurgicos", "col_moderna", "ruiz_cortines", "los_angeles",
        "hospital_metropolitano",
    ],
}

# Transbordos oficiales contemplados en el enunciado:
# (estación, línea_a, línea_b): tiempo base de transbordo (caminata + espera media en minutos)
TRANSFERS: Dict[Tuple[str, str, str], Dict] = {
    ("cuauhtemoc", "L1", "L2"): {
        "base_min": 4.5,
        "desc": "Cambio de nivel (L1 elevada ↔ L2 subterránea)",
        "mobility_extra_min": 3.0,
    },
    ("gral_zaragoza", "L2", "L3"): {
        "base_min": 3.0,
        "desc": "Conexión directa en estación terminal subterránea (L2 ↔ L3)",
        "mobility_extra_min": 1.5,
    },
    ("felix_u_gomez", "L1", "L3"): {
        "base_min": 4.0,
        "desc": "Pasarela elevada de correspondencia (L1 ↔ L3)",
        "mobility_extra_min": 2.5,
    },
}


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Calcula la distancia ortodrómica (en km) entre dos coordenadas GPS."""
    r = 6371.0
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = (
        math.sin(dphi / 2.0) ** 2
        + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2.0) ** 2
    )
    return 2.0 * r * math.atan2(math.sqrt(a), math.sqrt(1.0 - a))


def get_station_lines(station_id: str) -> List[str]:
    """Devuelve las líneas que pasan por una estación."""
    return [line for line, seq in LINE_SEQUENCES.items() if station_id in seq]


def get_all_stations_sorted() -> List[Dict]:
    """Lista ordenada alfabéticamente de estaciones para los selectores HTML."""
    result = []
    for sid, info in STATIONS.items():
        lines = get_station_lines(sid)
        result.append({
            "id": sid,
            "name": info["name"],
            "lines": lines,
            "is_underground": sid in SUBTERRANEAS,
            "is_transfer": len(lines) > 1,
        })
    result.sort(key=lambda item: item["name"])
    return result
