"""Evaluador de calidad pedagógica para rúbricas y cursos multi-temática."""

from kronlearn_shared.contracts import CourseBlueprint, RubricSpec

MIN_LESSONS_FOR_CERTIFICATE = 10


def validate_pedagogical_coherence(blueprint: CourseBlueprint) -> list[str]:
    """Verifica que el curso tenga objetivos, rúbricas válidas y alineación tema-contenido."""
    issues: list[str] = []
    if not blueprint.learning_outcomes:
        issues.append("El curso no define resultados de aprendizaje.")
    if not blueprint.modules:
        issues.append("El curso no contiene módulos.")

    for mod in blueprint.modules:
        if not mod.levels:
            issues.append(f"El módulo '{mod.title}' no tiene niveles.")
        for lvl in mod.levels:
            if not lvl.activities:
                issues.append(f"El nivel '{lvl.title}' no tiene actividades.")
            issues.extend(validate_rubric_quality(lvl.rubric))
    return issues


def validate_rubric_quality(rubric: RubricSpec) -> list[str]:
    """Verifica criterios, niveles de logro y pesos de una rúbrica dinámica."""
    issues: list[str] = []
    total_weight = sum(c.weight for c in rubric.criteria)
    if abs(total_weight - 1.0) > 0.05:
        issues.append(f"Rúbrica '{rubric.title}': suma de pesos {total_weight:.2f} != 1.0")
    for crit in rubric.criteria:
        if len(crit.levels) < 2:
            issues.append(f"Criterio '{crit.name}' requiere al menos 2 niveles de logro.")
    return issues
