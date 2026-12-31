# SPDX-License-Identifier: GPL-3.0-or-later
"""Blender translation tables. Stable finding codes and reports stay in English."""

_ES = {
    "Overview": "Resumen", "Interference": "Interferencias", "Animation": "Animación",
    "Geometry": "Geometría", "Assembly": "Ensamblaje", "Clearance": "Holgura",
    "Reports": "Informes", "Settings": "Configuración", "About": "Acerca de",
    "Scope": "Alcance", "Selected": "Selección", "Collection": "Colección",
    "View layer": "Capa de vista", "Contact tolerance": "Tolerancia de contacto",
    "Show candidates": "Mostrar candidatos", "Check surfaces": "Revisar superficies",
    "Export report": "Exportar informe", "Cancel scan": "Cancelar análisis",
    "Start": "Inicio", "End": "Fin", "Step": "Intervalo", "Format": "Formato",
    "Jump limits · 0 disables": "Límites de salto · 0 desactiva",
    "Uses Interference settings": "Usa ajustes de interferencias",
    "Translation jump": "Salto de posición", "Rotation jump": "Salto de rotación",
    "Scale jump": "Salto de escala", "Validate motion": "Validar movimiento",
    "Duplicate radius": "Radio de duplicados", "Minimum size": "Tamaño mínimo",
    "Maximum size": "Tamaño máximo", "Inspect geometry": "Revisar geometría",
    "Inspect assembly": "Revisar ensamblaje", "Minimum gap": "Holgura mínima",
    "Measure gaps": "Medir holguras", "Go to result": "Ir al resultado",
    "No findings in last scan": "Último análisis sin hallazgos",
    "Switch to Object Mode": "Cambia a modo Objeto",
    "Stop playback to inspect": "Detén la reproducción para revisar",
    "Surface estimates in mm": "Estimaciones entre superficies en mm",
    "Last completed inspection": "Último análisis completado",
    "Exclude selected pair": "Excluir par seleccionado",
    "Pair exclusions": "Pares excluidos", "Visible results": "Resultados visibles",
    "Work per tick (ms)": "Tiempo por ciclo (ms)", "Ready": "Listo", "Canceled": "Cancelado",
    "Local analysis · No telemetry": "Análisis local · Sin telemetría",
    "Review estimates before use": "Revisa las estimaciones antes de usarlas",
    "Hierarchy, pivots and constraints": "Jerarquía, pivotes y restricciones",
}
TRANSLATIONS = {
    locale: {(ctx, key): value for ctx in ("*", "Operator") for key, value in _ES.items()}
    for locale in ("es", "es_ES", "es_MX")
}
