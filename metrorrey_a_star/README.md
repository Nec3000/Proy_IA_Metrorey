# Metrorrey — Buscador de Ruta Óptima con A*

Aplicación web desarrollada en Python con **Flask** para calcular el trayecto óptimo entre dos estaciones de las Líneas 1, 2 y 3 del Metro de Monterrey (Metrorrey) mediante el algoritmo de búsqueda **A\***.

## Estructura del proyecto

```text
metrorrey_a_star/
├── app.py                  # Servidor web Flask y generación de datos para el plano SVG
├── requirements.txt        # Dependencias de Python (Flask)
├── README.md               # Documentación e instrucciones de uso
├── core/
│   ├── __init__.py
│   ├── data.py             # Estaciones, coordenadas GPS/SVG, líneas y transbordos
│   └── astar.py            # Implementación del algoritmo A*, g(n) y h(n)
├── templates/
│   └── index.html          # Interfaz web sencilla (formulario, resumen, plano SVG y tabla)
├── static/
│   └── style.css           # Estilos CSS sobrios y responsivos
└── tests/
    └── test_astar.py       # Pruebas unitarias (admisibilidad de h(n) y equivalencia con Dijkstra)
```

## Instalación y ejecución

1. Crear y activar un entorno virtual (opcional pero recomendable):
   ```bash
   python -m venv venv
   # En Linux / macOS:
   source venv/bin/activate
   # En Windows:
   venv\Scripts\activate
   ```

2. Instalar dependencias:
   ```bash
   pip install -r requirements.txt
   ```

3. Ejecutar la aplicación:
   ```bash
   python app.py
   ```

4. Abrir el navegador en `http://127.0.0.1:5000`.

## Ejecutar pruebas unitarias

```bash
python -m unittest discover -s tests -v
```

## Modelado del algoritmo A*

- **Espacio de estados**: Cada nodo se representa como `(estacion, linea)` para modelar de forma exacta los transbordos en las tres estaciones de correspondencia (`Cuauhtémoc`, `General Ignacio Zaragoza` y `Félix U. Gómez`).
- **Función de coste acumulado $g(n)$** (en minutos):
  - Tramo entre estaciones consecutivas: distancia real estimada (Haversine $	imes 1{,}08$) dividida entre la velocidad comercial de Metrorrey ($30	ext{ km/h}$), más el tiempo de parada ($0{,}40	ext{ min}$).
  - Transbordo: tiempo base de caminata y espera media según la estación ($3{,}0$ a $4{,}5	ext{ min}$).
  - Factores opcionales: hora punta, movilidad reducida y penalización por transbordos.
- **Función heurística $h(n)$** (en minutos):
  - Distancia geodésica en línea recta (fórmula de Haversine) hasta la estación destino dividida entre una velocidad optimista de $35	ext{ km/h}$.
  - Al ser siempre menor o igual que el tiempo real mínimo, $h(n)$ es **admisible y consistente**, garantizando la optimalidad de A\*.
