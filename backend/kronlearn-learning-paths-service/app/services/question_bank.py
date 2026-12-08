"""Banco de preguntas: barajado de opciones, plantillas de respaldo y completado de niveles.

Las plantillas son el respaldo de un nivel sin preguntas propias (decisión D4). Se usan al materializar un
curso y en el completado único de cursos antiguos (`app.scripts.complete_courses`), nunca al leer.
"""

import secrets

from kronlearn_shared.contracts import MIN_QUESTIONS_PER_LEVEL

from app.models.level import CourseLevel, LevelQuestion
from app.schemas.level import QuestionSeedIn


def shuffle_question(question: QuestionSeedIn) -> QuestionSeedIn:
    """Baraja el texto de las opciones conservando las letras, para que la clave no siga un patrón."""
    letters = sorted(question.options)
    texts = [question.options[k] for k in letters]
    right = question.options[question.correct_option]
    secrets.SystemRandom().shuffle(texts)
    options = dict(zip(letters, texts, strict=True))
    correct = next(k for k, v in options.items() if v == right)
    return question.model_copy(update={"options": options, "correct_option": correct})


def build_level_questions(
    topic: str, level_title: str, objectives: list[str] | None, count: int = 10
) -> list[QuestionSeedIn]:
    """Genera un banco mínimo de 10 preguntas variadas con 4 opciones y pista pedagógica."""
    clean_topic = (topic or "el tema").strip()
    clean_title = (level_title or clean_topic).strip()
    primary_obj = (
        objectives[0].strip()
        if objectives and objectives[0].strip()
        else f"Comprender y aplicar los fundamentos de {clean_topic}"
    )
    secondary_obj = (
        objectives[1].strip()
        if objectives and len(objectives) > 1 and objectives[1].strip()
        else f"Resolver casos prácticos reales de {clean_topic}"
    )

    bank: list[QuestionSeedIn] = [
        QuestionSeedIn(
            prompt=f"¿Cuál es el enfoque principal del nivel '{clean_title}'?",
            options={
                "A": primary_obj,
                "B": "Memorizar definiciones aisladas sin práctica",
                "C": "Omitir la retroalimentación formativa",
                "D": "Evitar la aplicación en escenarios reales",
            },
            correct_option="A",
            explanation=f"Piensa en la meta formativa central que guía '{clean_title}' en {clean_topic}.",
        ),
        QuestionSeedIn(
            prompt=f"Al comenzar a estudiar {clean_topic}, ¿qué estrategia facilita una comprensión sólida?",
            options={
                "A": "Saltar directamente a problemas avanzados sin base",
                "B": f"Conectar los conceptos base de {clean_topic} con ejemplos concretos",
                "C": "Evitar revisar errores durante la práctica",
                "D": "Estudiar sin definir objetivos medibles",
            },
            correct_option="B",
            explanation="El aprendizaje efectivo vincula la teoría inicial con ejemplos y práctica guiada.",
        ),
        QuestionSeedIn(
            prompt=f"¿Cómo se evidencia mejor el dominio práctico en '{clean_title}'?",
            options={
                "A": "Repitiendo un texto sin comprender su contexto",
                "B": "Ignorando las restricciones del problema",
                "C": f"Aplicando {secondary_obj.lower()} de forma autónoma y verificable",
                "D": "Dependiendo exclusivamente de soluciones copiadas",
            },
            correct_option="C",
            explanation="El dominio real se demuestra resolviendo situaciones concretas y justificando cada paso.",
        ),
        QuestionSeedIn(
            prompt=f"Ante un error frecuente al practicar {clean_topic}, ¿cuál es la acción más recomendada?",
            options={
                "A": "Abandonar el ejercicio y pasar al siguiente sin revisarlo",
                "B": "Repetir exactamente el mismo procedimiento esperando otro resultado",
                "C": "Ocultar el fallo para avanzar más rápido",
                "D": "Analizar la causa raíz del error y ajustar el criterio aplicado",
            },
            correct_option="D",
            explanation="La retroalimentación formativa transforma cada error en un punto concreto de mejora.",
        ),
        QuestionSeedIn(
            prompt=f"¿Qué papel cumple la descomposición de problemas dentro de {clean_topic}?",
            options={
                "A": "Dividir un reto complejo en pasos manejables y verificables",
                "B": "Aumentar la complejidad innecesariamente",
                "C": "Eliminar la necesidad de validar resultados",
                "D": "Reemplazar por completo los fundamentos teóricos",
            },
            correct_option="A",
            explanation="Separar un problema grande en subproblemas claros reduce errores y acelera el análisis.",
        ),
        QuestionSeedIn(
            prompt=f"Al evaluar una solución propuesta en {clean_topic}, ¿qué criterio es prioritario?",
            options={
                "A": "Que sea la más extensa aunque no resuelva el problema",
                "B": "Que cumpla el objetivo con precisión, claridad y evidencia verificable",
                "C": "Que utilice terminología compleja sin justificación",
                "D": "Que ignore el impacto en el contexto de uso",
            },
            correct_option="B",
            explanation="Una buena solución se mide por su eficacia, claridad y respaldo frente al objetivo.",
        ),
        QuestionSeedIn(
            prompt=f"¿Por qué es importante practicar con casos variados en '{clean_title}'?",
            options={
                "A": "Para memorizar una única respuesta fija",
                "B": "Para evitar aplicar criterios propios",
                "C": "Para transferir el conocimiento a contextos nuevos y detectar patrones",
                "D": "Para reducir el tiempo de reflexión crítica",
            },
            correct_option="C",
            explanation="La transferencia de aprendizaje ocurre cuando aplicas un concepto en escenarios distintos.",
        ),
        QuestionSeedIn(
            prompt=f"¿Qué indica una buena autoevaluación antes de cerrar '{clean_title}'?",
            options={
                "A": "Suponer que todo está dominado sin comprobarlo",
                "B": "Evitar preguntas que pongan a prueba los conceptos clave",
                "C": "Medir el avance solo por el tiempo frente a la pantalla",
                "D": f"Poder explicar con tus palabras los principios de {clean_topic} y resolver ejercicios",
            },
            correct_option="D",
            explanation="Explicar un concepto con claridad y aplicarlo sin apoyo confirma que lo comprendiste.",
        ),
        QuestionSeedIn(
            prompt=f"Cuando combinas teoría y práctica en {clean_topic}, ¿qué resultado obtienes?",
            options={
                "A": "Mayor retención a largo plazo y criterio para tomar decisiones",
                "B": "Menor capacidad para resolver casos inéditos",
                "C": "Dependencia absoluta de guías paso a paso",
                "D": "Confusión permanente entre conceptos básicos",
            },
            correct_option="A",
            explanation="La práctica activa consolida la memoria de largo plazo y fortalece el criterio técnico.",
        ),
        QuestionSeedIn(
            prompt=f"¿Cuál es el siguiente paso lógico tras dominar los fundamentos de '{clean_title}'?",
            options={
                "A": "Dejar de practicar indefinidamente",
                "B": f"Integrar lo aprendido en proyectos o niveles más avanzados de {clean_topic}",
                "C": "Descartar los principios básicos aprendidos",
                "D": "Evitar cualquier evaluación posterior",
            },
            correct_option="B",
            explanation="Cada nivel sirve como base acumulativa para desafíos progresivamente más complejos.",
        ),
    ]
    return [shuffle_question(q) for q in bank[:count]]



def complete_level_questions(level: CourseLevel, topic: str, min_count: int = MIN_QUESTIONS_PER_LEVEL) -> bool:
    """Completa un nivel hasta `min_count` preguntas de 4 opciones con explicación. No hace commit.

    Devuelve True si cambió algo.
    """
    changed = False
    for q in level.questions:
        if not (q.explanation or "").strip():
            q.explanation = (
                f"Revisa el objetivo principal de '{level.title}' y descarta las opciones que contradicen la práctica."
            )
            changed = True
        if isinstance(q.options, dict) and "D" not in q.options and len(q.options) == 3:
            q.options = {**q.options, "D": "Evitar la aplicación en escenarios reales"}
            changed = True

    existing = {q.prompt.strip().lower() for q in level.questions}
    for candidate in build_level_questions(topic, level.title, level.learning_objectives or [], count=min_count):
        if len(level.questions) >= min_count:
            break
        if candidate.prompt.strip().lower() in existing:
            continue
        level.questions.append(
            LevelQuestion(
                prompt=candidate.prompt,
                options=candidate.options,
                correct_option=candidate.correct_option,
                explanation=candidate.explanation,
            )
        )
        existing.add(candidate.prompt.strip().lower())
        changed = True
    return changed
