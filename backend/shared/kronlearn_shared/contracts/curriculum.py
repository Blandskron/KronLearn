"""Rutas de curriculum que usan otros servicios.

``course_me`` devuelve el ``CourseBlueprint`` de un curso del usuario autenticado (JWT del propio estudiante):
learning-paths lo pide en el servidor para materializar el curso, en vez de confiar en el que envía el navegador.
"""

CURRICULUM_ENDPOINTS: dict[str, tuple[str, str]] = {
    "course_me": ("GET", "/api/v1/curriculum/courses/{course_id}"),
}


def curriculum_url(base_url: str, endpoint: str, **path_params: str) -> str:
    """URL absoluta de una ruta registrada; los parámetros de ruta deben venir ya codificados."""
    _, path = CURRICULUM_ENDPOINTS[endpoint]
    return base_url.rstrip("/") + path.format(**path_params)
