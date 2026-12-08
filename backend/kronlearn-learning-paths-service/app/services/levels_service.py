"""Lógica de progresión por curso, evaluación en servidor y emisión de certificados."""

from datetime import datetime, timezone
import logging
import secrets

import httpx
from fastapi import HTTPException, status
from kronlearn_shared.contracts import (
    CourseBlueprint,
    LevelApprovalContract,
    LevelApprovalResultContract,
    PointsAwardContract,
    PointsSourceLiteral,
    gamification_url,
)
from kronlearn_shared.http import InternalServiceClient
from kronlearn_shared.observability import get_trace_id
from kronlearn_shared.orchestration import MIN_LESSONS_FOR_CERTIFICATE
from kronlearn_shared.security import AuthUser, SlidingWindowRateLimiter, resolve_internal_api_key
from sqlalchemy import func, inspect, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.metrics import ATTEMPT_COOLDOWNS, CERTIFICATES, COURSES_CREATED, LEVEL_APPROVALS, LEVEL_ATTEMPTS
from app.models.level import Course, CourseLevel, LevelQuestion
from app.repositories.levels_repo import LevelsRepository
from app.schemas.level import (
    CourseCreateIn,
    CourseTreeOut,
    EvaluateLevelIn,
    EvaluateLevelOut,
    LearningProgressSummaryOut,
    LevelNodeOut,
    LevelSeedIn,
    QuestionResultOut,
    QuestionSeedIn,
)

logger = logging.getLogger(__name__)

SOURCE_BLUEPRINT = "blueprint"
SOURCE_AUTHORING = "authoring"
_ATTEMPTS = SlidingWindowRateLimiter()


def problem(status_code: int, code: str, message: str, headers: dict[str, str] | None = None) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message}, headers=headers)


def shuffle_question(question: QuestionSeedIn) -> QuestionSeedIn:
    """Baraja el texto de las opciones conservando las letras, para que la clave no siga un patrón."""
    letters = sorted(question.options)
    texts = [question.options[k] for k in letters]
    right = question.options[question.correct_option]
    secrets.SystemRandom().shuffle(texts)
    options = dict(zip(letters, texts, strict=True))
    correct = next(k for k, v in options.items() if v == right)
    return question.model_copy(update={"options": options, "correct_option": correct})


def course_source(course: Course) -> str:
    """Origen del curso. Los cursos previos a la marca se deducen: con rúbrica = blueprint, sin ella = autoría."""
    meta = course.generation_metadata if isinstance(course.generation_metadata, dict) else {}
    source = meta.get("source")
    if source in (SOURCE_BLUEPRINT, SOURCE_AUTHORING):
        return source
    return SOURCE_BLUEPRINT if any(lvl.rubric_id for lvl in course.levels) else SOURCE_AUTHORING


def is_certifiable(course: Course) -> bool:
    """Solo los cursos materializados desde un blueprint otorgan puntos y certificado (decisión D1 del roadmap)."""
    return course_source(course) == SOURCE_BLUEPRINT


class LevelsService:
    SERVICE_NAME = "levels"
    MIN_QUESTIONS_PER_LEVEL = 10
    _http_client: InternalServiceClient = InternalServiceClient(timeout_seconds=5.0)

    @classmethod
    async def aclose_http_client(cls) -> None:
        await cls._http_client.aclose()
    MIN_LEVELS_FOR_CERTIFICATE = MIN_LESSONS_FOR_CERTIFICATE

    _LESSON_EXPANSION_TEMPLATES: tuple[tuple[str, str], ...] = (
        ("Fundamentos", "Conceptos y terminología clave"),
        ("Fundamentos", "Principios operativos esenciales"),
        ("Fundamentos", "Análisis de casos base"),
        ("Fundamentos", "Práctica estructurada de fundamentos"),
        ("Aplicación Práctica", "Resolución de problemas intermedios"),
        ("Aplicación Práctica", "Herramientas y buenas prácticas"),
        ("Aplicación Práctica", "Diagnóstico y corrección de errores"),
        ("Aplicación Práctica", "Optimización y criterios de calidad"),
        ("Aplicación Práctica", "Proyecto aplicado guiado"),
        ("Aplicación Práctica", "Desafío integrador y síntesis final"),
    )

    @staticmethod
    def _headers(token: str | None = None, api_key: str | None = None) -> dict[str, str]:
        headers: dict[str, str] = {}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        if api_key:
            headers["X-API-KEY"] = api_key
        trace_id = get_trace_id()
        if trace_id:
            headers["X-Trace-ID"] = trace_id
        return headers

    @staticmethod
    def _build_level_questions(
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
        return [shuffle_question(q) for q in bank[: max(count, len(bank))]]

    @classmethod
    def ensure_min_questions(
        cls, db: Session, level: CourseLevel, min_count: int = MIN_QUESTIONS_PER_LEVEL
    ) -> list[LevelQuestion]:
        """Completa hasta `min_count` preguntas con pista en niveles materializados de blueprint."""
        if not level.rubric_id:
            return level.questions

        changed = False
        for q in level.questions:
            if not q.explanation or not q.explanation.strip():
                q.explanation = (
                    f"Revisa el objetivo principal de '{level.title}' y descarta las opciones que contradicen la práctica."
                )
                changed = True
            if isinstance(q.options, dict) and "D" not in q.options and len(q.options) == 3:
                q.options = {**q.options, "D": "Evitar la aplicación en escenarios reales"}
                changed = True

        if len(level.questions) < min_count:
            existing_prompts = {q.prompt.strip().lower() for q in level.questions}
            topic = level.course.topic if level.course else level.title
            candidates = cls._build_level_questions(
                topic=topic,
                level_title=level.title,
                objectives=level.learning_objectives or [],
                count=min_count,
            )
            for cand in candidates:
                if len(level.questions) >= min_count:
                    break
                if cand.prompt.strip().lower() in existing_prompts:
                    continue
                new_q = LevelQuestion(
                    level_id=level.id,
                    prompt=cand.prompt,
                    options=cand.options,
                    correct_option=cand.correct_option,
                    explanation=cand.explanation,
                )
                level.questions.append(new_q)
                existing_prompts.add(cand.prompt.strip().lower())
                changed = True

        if changed:
            db.commit()
            db.refresh(level)
        return level.questions

    @classmethod
    async def sync_course_artifacts_to_activities(
        cls, course: Course, blueprint: CourseBlueprint | None = None
    ) -> None:
        """Sincroniza actividades estructuradas y glosario del curso hacia kronlearn-activities-service."""
        settings = get_settings()
        api_key = cls._internal_api_key(settings)
        if not settings.ACTIVITIES_URL or not api_key:
            logger.warning("Sincronización con activities omitida: falta ACTIVITIES_URL o la clave levels:")
            return

        bp_activities_by_idx: dict[int, list] = {}
        if blueprint:
            idx = 1
            for mod in sorted(blueprint.modules, key=lambda m: m.order):
                for lvl in sorted(mod.levels, key=lambda item: item.order):
                    bp_activities_by_idx[idx] = list(lvl.activities or [])
                    idx += 1

        activities_payload: list[dict] = []
        for lvl in sorted(course.levels, key=lambda item: item.order_index):
            bp_acts = bp_activities_by_idx.get(lvl.order_index, [])
            objectives = lvl.learning_objectives or [f"Dominar los fundamentos de {lvl.title}"]
            objectives_md = "\n".join(f"- {obj}" for obj in objectives)
            if bp_acts:
                for act in bp_acts:
                    md = act.content_markdown or (
                        f"# {lvl.title}\n\n"
                        f"## Instrucciones\n{act.instructions}\n\n"
                        f"## Objetivos de aprendizaje\n{objectives_md}\n\n"
                        f"> [!TIP]\n> Completa tus notas personales y realiza la evaluación de 10 preguntas para aprobar esta lección."
                    )
                    activities_payload.append(
                        {
                            "level_id": lvl.id,
                            "title": act.title,
                            "kind": act.kind,
                            "instructions": act.instructions,
                            "content_markdown": md,
                            "estimated_minutes": act.estimated_minutes,
                            "metadata": {"order_index": lvl.order_index, "rubric_id": lvl.rubric_id},
                        }
                    )
            else:
                md = (
                    f"# {lvl.title}\n\n"
                    f"## Objetivos de la lección\n{objectives_md}\n\n"
                    f"## Actividad guiada\n"
                    f"Analiza los conceptos clave de **{course.topic}**, documenta tus conclusiones en las notas "
                    f"personales y valida tu aprendizaje en la evaluación de 10 preguntas."
                )
                activities_payload.append(
                    {
                        "level_id": lvl.id,
                        "title": f"Lección {lvl.order_index}: {lvl.title}",
                        "kind": "lesson" if lvl.order_index <= 5 else "practice",
                        "instructions": f"Estudia la lección '{lvl.title}' y completa la evaluación de 10 preguntas.",
                        "content_markdown": md,
                        "estimated_minutes": 20,
                        "metadata": {"order_index": lvl.order_index, "rubric_id": lvl.rubric_id},
                    }
                )

        headers = cls._headers(api_key=api_key)
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                if activities_payload:
                    r_act = await client.post(
                        f"{settings.ACTIVITIES_URL}/api/v1/activities/batch",
                        json={
                            "course_id": course.id,
                            "topic": course.topic,
                            "activities": activities_payload,
                        },
                        headers=headers,
                    )
                    if r_act.status_code not in (200, 201):
                        logger.warning("Sync activities/batch devolvió HTTP %s", r_act.status_code)

                glossary_terms = (blueprint.glossary_terms if blueprint else None) or {}
                if glossary_terms:
                    r_gl = await client.post(
                        f"{settings.ACTIVITIES_URL}/api/v1/glossary/batch",
                        json={
                            "course_id": course.id,
                            "topic": course.topic,
                            "terms": [
                                {"term": k, "definition": v}
                                for k, v in glossary_terms.items()
                                if k and v
                            ],
                        },
                        headers=headers,
                    )
                    if r_gl.status_code not in (200, 201):
                        logger.warning("Sync glossary/batch devolvió HTTP %s", r_gl.status_code)
        except Exception as exc:
            logger.warning("No se pudo sincronizar actividades/glosario con activities-service: %s", exc)

    @classmethod
    def materialize_blueprint(cls, db: Session, user_ref: str, blueprint: CourseBlueprint) -> Course:
        has_rubrics_table = inspect(db.get_bind()).has_table("rubrics")
        levels_in: list[LevelSeedIn] = []
        order = 1
        for mod in sorted(blueprint.modules, key=lambda m: m.order):
            for lvl in sorted(mod.levels, key=lambda item: item.order):
                if has_rubrics_table and lvl.rubric and lvl.rubric.rubric_id:
                    db.execute(
                        text(
                            "INSERT INTO rubrics (id, title, passing_threshold, evaluation_methodology, created_at) "
                            "VALUES (:id, :title, :passing_threshold, :evaluation_methodology, :created_at) "
                            "ON CONFLICT (id) DO NOTHING"
                        ),
                        {
                            "id": lvl.rubric.rubric_id,
                            "title": lvl.rubric.title,
                            "passing_threshold": lvl.rubric.passing_threshold,
                            "evaluation_methodology": lvl.rubric.evaluation_methodology,
                            "created_at": datetime.now(timezone.utc),
                        },
                    )
                level_questions = cls._build_level_questions(
                    topic=blueprint.topic,
                    level_title=lvl.title,
                    objectives=lvl.learning_objectives,
                    count=cls.MIN_QUESTIONS_PER_LEVEL,
                )
                levels_in.append(
                    LevelSeedIn(
                        order_index=order,
                        title=f"{mod.title}: {lvl.title}",
                        learning_objectives=lvl.learning_objectives,
                        passing_threshold=lvl.rubric.passing_threshold,
                        rubric_id=lvl.rubric.rubric_id,
                        questions=level_questions,
                    )
                )
                order += 1
        if not levels_in:
            raise problem(
                status.HTTP_422_UNPROCESSABLE_ENTITY, "empty_blueprint", "El blueprint no contiene niveles para materializar"
            )

        # Garantizar mínimo 10 lecciones de 10 preguntas cada una por tema materializado
        base_rubric_id = levels_in[-1].rubric_id
        existing_titles = {lvl.title.strip().lower() for lvl in levels_in}
        for mod_label, lesson_label in cls._LESSON_EXPANSION_TEMPLATES:
            if len(levels_in) >= cls.MIN_LEVELS_FOR_CERTIFICATE:
                break
            full_title = f"{mod_label} de {blueprint.topic}: {lesson_label} en {blueprint.topic}"
            if full_title.strip().lower() in existing_titles:
                continue
            objectives = [
                f"{lesson_label} aplicados a {blueprint.topic}",
                f"Resolver casos prácticos de {blueprint.topic}",
            ]
            levels_in.append(
                LevelSeedIn(
                    order_index=order,
                    title=full_title,
                    learning_objectives=objectives,
                    passing_threshold=70.0 if order <= 5 else 75.0,
                    rubric_id=base_rubric_id,
                    questions=cls._build_level_questions(
                        topic=blueprint.topic,
                        level_title=full_title,
                        objectives=objectives,
                        count=cls.MIN_QUESTIONS_PER_LEVEL,
                    ),
                )
            )
            existing_titles.add(full_title.strip().lower())
            order += 1

        course = LevelsRepository.create_course(
            db,
            user_ref,
            CourseCreateIn(
                topic=blueprint.topic,
                title=blueprint.title,
                description=blueprint.description,
                levels=levels_in,
            ),
            generation_metadata={"source": SOURCE_BLUEPRINT, "blueprint_course_id": blueprint.course_id},
            learning_outcomes=list(blueprint.learning_outcomes),
        )
        COURSES_CREATED.inc(source=SOURCE_BLUEPRINT)
        return course

    @classmethod
    def create_authored_course(cls, db: Session, user: AuthUser, data: CourseCreateIn) -> Course:
        """Curso de autoría: solo roles de autor; es de práctica (sin puntos ni certificado) hasta el catálogo."""
        if not user.has_any_role(get_settings().authoring_roles):
            raise problem(
                status.HTTP_403_FORBIDDEN, "authoring_forbidden", "Solo instructores o administradores pueden crear cursos"
            )
        levels = [
            lvl.model_copy(update={"questions": [shuffle_question(q) for q in lvl.questions]}) for lvl in data.levels
        ]
        course = LevelsRepository.create_course(
            db,
            user.user_ref,
            data.model_copy(update={"levels": levels}),
            generation_metadata={"source": SOURCE_AUTHORING},
        )
        COURSES_CREATED.inc(source=SOURCE_AUTHORING)
        return course

    @classmethod
    def ensure_min_levels_for_course(
        cls, db: Session, course: Course, min_levels: int = MIN_LEVELS_FOR_CERTIFICATE
    ) -> None:
        """Expande cursos materializados existentes con menos de 10 lecciones hasta 10 lecciones x 10 preguntas."""
        if not course.levels or not any(lvl.rubric_id for lvl in course.levels):
            return
        if len(course.levels) >= min_levels:
            return

        base_rubric_id = next((lvl.rubric_id for lvl in reversed(course.levels) if lvl.rubric_id), None)
        existing_titles = {lvl.title.strip().lower() for lvl in course.levels}
        next_order = max(lvl.order_index for lvl in course.levels) + 1
        added = False

        for mod_label, lesson_label in cls._LESSON_EXPANSION_TEMPLATES:
            if len(course.levels) >= min_levels:
                break
            full_title = f"{mod_label} de {course.topic}: {lesson_label} en {course.topic}"
            if full_title.strip().lower() in existing_titles:
                continue
            objectives = [
                f"{lesson_label} aplicados a {course.topic}",
                f"Resolver casos prácticos de {course.topic}",
            ]
            new_lvl = CourseLevel(
                course_id=course.id,
                order_index=next_order,
                title=full_title,
                learning_objectives=objectives,
                passing_threshold=70.0 if next_order <= 5 else 75.0,
                rubric_id=base_rubric_id,
            )
            for q_seed in cls._build_level_questions(
                topic=course.topic,
                level_title=full_title,
                objectives=objectives,
                count=cls.MIN_QUESTIONS_PER_LEVEL,
            ):
                new_lvl.questions.append(
                    LevelQuestion(
                        prompt=q_seed.prompt,
                        options=q_seed.options,
                        correct_option=q_seed.correct_option,
                        explanation=q_seed.explanation,
                    )
                )
            course.levels.append(new_lvl)
            existing_titles.add(full_title.strip().lower())
            next_order += 1
            added = True

        if added:
            db.commit()
            db.refresh(course)

    @classmethod
    def list_user_courses_tree(cls, db: Session, user_ref: str) -> list[CourseTreeOut]:
        """Árbol de cursos con un estado por nivel. Desbloqueo secuencial POR CURSO (nunca global)."""
        courses = LevelsRepository.list_courses_for_user(db, user_ref)
        for course in courses:
            cls.ensure_min_levels_for_course(db, course)
        progress_map = LevelsRepository.get_user_progress_map(db, user_ref)
        completions = LevelsRepository.get_completions_map(db, user_ref)

        trees: list[CourseTreeOut] = []
        for course in courses:
            previous_passed = True  # El nivel 1 de CADA curso siempre inicia disponible
            nodes: list[LevelNodeOut] = []
            for lvl in sorted(course.levels, key=lambda item: item.order_index):
                prog = progress_map.get(lvl.id)
                if prog and prog.passed:
                    state = "passed"
                elif not previous_passed:
                    state = "locked"
                elif prog:
                    state = "in_progress"
                else:
                    state = "available"
                nodes.append(
                    LevelNodeOut(
                        id=lvl.id,
                        order_index=lvl.order_index,
                        title=lvl.title,
                        passing_threshold=lvl.passing_threshold,
                        state=state,
                        best_score=prog.score if prog else None,
                    )
                )
                previous_passed = state == "passed"
            completion = completions.get(course.id)
            trees.append(
                CourseTreeOut(
                    course_id=course.id,
                    topic=course.topic,
                    title=course.title,
                    description=course.description or "",
                    source=course_source(course),
                    certifiable=is_certifiable(course),
                    completed=bool(nodes) and all(n.state == "passed" for n in nodes),
                    completed_at=completion.completed_at if completion else None,
                    certificate_code=completion.certificate_code if completion else None,
                    levels=nodes,
                )
            )
        return trees

    @classmethod
    def progress_summary(cls, db: Session, user_ref: str) -> LearningProgressSummaryOut:
        """Conteos para otros servicios; no lee niveles ni escribe (a diferencia del árbol)."""
        courses = LevelsRepository.list_courses_for_user(db, user_ref)
        progress_map = LevelsRepository.get_user_progress_map(db, user_ref)
        completions = LevelsRepository.get_completions_map(db, user_ref)
        levels_total = sum(len(c.levels) for c in courses)
        levels_passed = sum(1 for c in courses for lvl in c.levels if progress_map.get(lvl.id) and progress_map[lvl.id].passed)
        courses_completed = sum(
            1 for c in courses if c.levels and all(progress_map.get(lvl.id) and progress_map[lvl.id].passed for lvl in c.levels)
        )
        return LearningProgressSummaryOut(
            user_ref=user_ref,
            courses_total=len(courses),
            courses_completed=courses_completed,
            levels_total=levels_total,
            levels_passed=levels_passed,
            certificates=sum(1 for c in completions.values() if c.certificate_code),
        )

    @classmethod
    def approve_level(
        cls, db: Session, level_id: str, approval: LevelApprovalContract, caller: str
    ) -> LevelApprovalResultContract:
        """Aprobación pedagógica: marca el nivel como aprobado para el estudiante y devuelve el siguiente.

        Idempotente. No otorga puntos (no es un intento del estudiante) y deja constancia de quién aprobó.
        """
        level = LevelsRepository.get_level_with_questions(db, level_id)
        if not level or level.course.user_ref != approval.user_ref:
            raise problem(status.HTTP_404_NOT_FOUND, "level_not_found", "El nivel no existe para ese estudiante")
        current = LevelsRepository.get_user_progress_map(db, approval.user_ref).get(level.id)
        score = max(level.passing_threshold, current.score if current else 0.0)
        reviewer = f", revisor {approval.reviewer_ref}" if approval.reviewer_ref else ""
        LevelsRepository.upsert_level_progress(
            db=db,
            user_ref=approval.user_ref,
            course_id=level.course_id,
            level_id=level.id,
            score=score,
            passed=True,
            feedback=f"Nivel aprobado por revisión pedagógica ({caller}{reviewer}).",
        )
        LEVEL_APPROVALS.inc(service=caller)
        logger.info("Nivel aprobado por revisión pedagógica (servicio=%s, nivel=%s)", caller, level.id)
        ordered = sorted(level.course.levels, key=lambda lv: lv.order_index)
        following = [lv for lv in ordered if lv.order_index > level.order_index]
        return LevelApprovalResultContract(
            level_id=level.id, user_ref=approval.user_ref, next_level_id=following[0].id if following else None
        )

    @classmethod
    def _internal_api_key(cls, settings) -> str:
        return resolve_internal_api_key(settings.INTERNAL_API_KEYS, cls.SERVICE_NAME)

    @classmethod
    async def _award_points(
        cls,
        user_ref: str,
        points: int,
        reason: str,
        *,
        source: PointsSourceLiteral,
        source_ref: str,
        idempotency_key: str,
    ) -> None:
        """Otorga puntos en gamification (best-effort): nunca bloquea la evaluación, pero registra cada fallo.

        La idempotency_key es determinista por evento, así que los reintentos y los envíos duplicados
        del mismo nivel o curso no otorgan dos veces.
        """
        settings = get_settings()
        if points == 0:
            return
        api_key = cls._internal_api_key(settings)
        if not api_key:
            logger.warning("Puntos omitidos (%s): sin INTERNAL_API_KEYS configurada", idempotency_key)
            return
        award = PointsAwardContract(
            user_ref=user_ref,
            points=points,
            reason=reason[:255],
            source=source,
            source_ref=source_ref,
            idempotency_key=idempotency_key,
        )
        res = await cls._http_client.post_json(
            gamification_url(settings.GAMIFICATION_URL, "award"),
            payload=award.model_dump(mode="json"),
            api_key=api_key,
            default={},
            retries=2,
        )
        if not res.ok:
            logger.warning(
                "No se pudieron otorgar puntos (%s, status=%s, error=%s)",
                idempotency_key,
                res.status_code,
                res.error,
            )

    @classmethod
    async def _issue_certificate(
        cls,
        user: AuthUser,
        course: Course,
        evaluation_score: float | None = None,
    ) -> str | None:
        settings = get_settings()
        student_name = user.username or user.email or user.user_ref
        score_val = round(float(evaluation_score), 2) if evaluation_score is not None else None
        cert_type = "achievement" if score_val is not None and score_val >= 70.0 else "completion"
        payload = {
            "user_ref": user.user_ref,
            "student_name": student_name,
            "course_name": course.title,
            "discipline": course.topic,
            "course_id": course.id,
            "certificate_type": cert_type,
            "evaluation_score": score_val,
            "idempotency_key": f"course:{course.id}:user:{user.user_ref}",
        }
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                r = await client.post(
                    f"{settings.CERTIFICATES_URL}/certificates/",
                    json=payload,
                    headers=cls._headers(token=user.raw_token, api_key=cls._internal_api_key(settings)),
                )
                if r.status_code in (200, 201):
                    return r.json().get("certificate_code")
                logger.warning("Emisión de certificado devolvió HTTP %s: %s", r.status_code, r.text[:200])
        except Exception as exc:
            logger.warning("No se pudo emitir certificado: %s", exc)
        return None

    @classmethod
    def ensure_level_accessible(cls, db: Session, user_ref: str, level: CourseLevel) -> dict:
        """Verifica propiedad del curso y desbloqueo secuencial de niveles previos."""
        if level.course.user_ref != user_ref:
            raise problem(status.HTTP_403_FORBIDDEN, "level_forbidden", "No tienes acceso a este nivel")
        progress_map = LevelsRepository.get_user_progress_map(db, user_ref)
        for prior in level.course.levels:
            if prior.order_index < level.order_index:
                prior_prog = progress_map.get(prior.id)
                if not (prior_prog and prior_prog.passed):
                    raise problem(
                        status.HTTP_403_FORBIDDEN,
                        "level_locked",
                        "Nivel bloqueado: completa los niveles anteriores primero",
                    )
        return progress_map

    @classmethod
    def _check_attempt_allowed(cls, user_ref: str, level_id: str) -> None:
        """Enfriamiento por nivel (decisión D2): evita adivinar la clave con reintentos inmediatos."""
        limit = get_settings().LEVEL_ATTEMPTS_PER_HOUR
        try:
            _ATTEMPTS.check(f"{user_ref}:{level_id}", limit=limit, window_seconds=3600)
        except HTTPException as exc:
            ATTEMPT_COOLDOWNS.inc()
            raise problem(
                status.HTTP_429_TOO_MANY_REQUESTS,
                "attempt_cooldown",
                f"Ya usaste tus {limit} intentos de esta hora para este nivel. Repasa la lección y vuelve más tarde.",
                headers=exc.headers,
            ) from exc

    @staticmethod
    def reset_attempts() -> None:
        _ATTEMPTS.reset()

    @classmethod
    def _meets_certificate_policy(cls, db: Session, course: Course, progress_map: dict) -> tuple[bool, float, str]:
        """Criterio objetivo (decisión D3): 10 lecciones de 10 preguntas, todas aprobadas y promedio mínimo."""
        settings = get_settings()
        levels = course.levels
        question_counts = dict(
            db.query(LevelQuestion.level_id, func.count(LevelQuestion.id))
            .filter(LevelQuestion.level_id.in_([lvl.id for lvl in levels]))
            .group_by(LevelQuestion.level_id)
            .all()
        )
        scores = [float(progress_map[lvl.id].score) for lvl in levels if lvl.id in progress_map]
        average = round(sum(scores) / len(scores), 2) if scores else 0.0
        if len(levels) < cls.MIN_LEVELS_FOR_CERTIFICATE or min(
            (question_counts.get(lvl.id, 0) for lvl in levels), default=0
        ) < cls.MIN_QUESTIONS_PER_LEVEL:
            return (
                False,
                average,
                f" Para obtener certificado se requieren al menos {cls.MIN_LEVELS_FOR_CERTIFICATE} lecciones "
                f"de {cls.MIN_QUESTIONS_PER_LEVEL} preguntas cada una.",
            )
        if average < settings.CERTIFICATE_MIN_AVERAGE:
            return (
                False,
                average,
                f" Tu promedio del curso es {average:.1f}% y el certificado requiere "
                f"{settings.CERTIFICATE_MIN_AVERAGE:.1f}%: mejora tus niveles con menor puntaje.",
            )
        return True, average, ""

    @classmethod
    async def evaluate_level(cls, db: Session, user: AuthUser, payload: EvaluateLevelIn) -> EvaluateLevelOut:
        """Corrige contra la clave guardada (nunca la del cliente) y decide puntos y certificado."""
        settings = get_settings()
        level: CourseLevel | None = LevelsRepository.get_level_with_questions(db, payload.level_id)
        if not level:
            raise problem(status.HTTP_404_NOT_FOUND, "level_not_found", "Nivel no encontrado")
        prior_progress_map = cls.ensure_level_accessible(db, user.user_ref, level)
        if not level.questions:
            raise problem(status.HTTP_400_BAD_REQUEST, "level_without_questions", "El nivel no tiene preguntas")

        submitted_by_qid: dict[str, str] = {}
        for ans in payload.answers:
            if ans.question_id in submitted_by_qid:
                raise problem(
                    status.HTTP_400_BAD_REQUEST,
                    "duplicate_answer",
                    "No se permiten respuestas duplicadas para la misma pregunta",
                )
            submitted_by_qid[ans.question_id] = ans.selected_option.strip().upper()
        known = {q.id for q in level.questions}
        if set(submitted_by_qid) - known:
            raise problem(
                status.HTTP_422_UNPROCESSABLE_ENTITY,
                "unknown_question",
                "Hay respuestas a preguntas que no pertenecen a este nivel",
            )
        cls._check_attempt_allowed(user.user_ref, level.id)

        results = [
            QuestionResultOut(
                question_id=q.id,
                correct=submitted_by_qid.get(q.id) == q.correct_option.strip().upper(),
                explanation=q.explanation or "",
            )
            for q in level.questions
        ]
        correct_count = sum(1 for r in results if r.correct)
        score = round((correct_count / len(level.questions)) * 100.0, 2)
        passed = score >= level.passing_threshold
        was_already_passed = bool(prior_progress_map.get(level.id) and prior_progress_map[level.id].passed)
        certifiable = is_certifiable(level.course)
        feedback = (
            f"¡Nivel '{level.title}' superado con {score:.1f}%!"
            if passed
            else f"Obtuviste {score:.1f}% (requerido: {level.passing_threshold:.1f}%). Repasa y vuelve a intentarlo."
        )
        if not certifiable:
            feedback += " Este es un curso de práctica: no otorga puntos ni certificado."

        LevelsRepository.upsert_level_progress(
            db=db,
            user_ref=user.user_ref,
            course_id=level.course_id,
            level_id=level.id,
            score=score,
            passed=passed,
            feedback=feedback,
        )
        LEVEL_ATTEMPTS.inc(result="passed" if passed else "failed")

        if certifiable and passed and not was_already_passed:
            await cls._award_points(
                user.user_ref,
                settings.POINTS_PER_LEVEL,
                f"Nivel completado: {level.title}",
                source="level_passed",
                source_ref=level.id,
                idempotency_key=f"level-pass:{level.id}",
            )

        progress_map = LevelsRepository.get_user_progress_map(db, user.user_ref)
        course_completed = all(
            bool(progress_map.get(lvl.id) and progress_map[lvl.id].passed) for lvl in level.course.levels
        )

        certificate_code: str | None = None
        if course_completed and certifiable:
            eligible, average, note = cls._meets_certificate_policy(db, level.course, progress_map)
            if not eligible:
                CERTIFICATES.inc(outcome="policy_unmet")
                feedback += note
            else:
                completion, is_new = LevelsRepository.get_or_create_course_completion(
                    db, user.user_ref, level.course_id
                )
                if is_new:
                    await cls._award_points(
                        user.user_ref,
                        settings.POINTS_COURSE_BONUS,
                        f"Curso completado: {level.course.title}",
                        source="course_completed",
                        source_ref=level.course_id,
                        idempotency_key=f"course-complete:{level.course_id}",
                    )
                certificate_code = completion.certificate_code
                if not certificate_code:
                    certificate_code = await cls._issue_certificate(user, level.course, evaluation_score=average)
                    if certificate_code:
                        LevelsRepository.get_or_create_course_completion(
                            db, user.user_ref, level.course_id, certificate_code=certificate_code
                        )
                    CERTIFICATES.inc(outcome="issued" if certificate_code else "issuer_failed")

        return EvaluateLevelOut(
            level_id=level.id,
            course_id=level.course_id,
            score=score,
            threshold=level.passing_threshold,
            passed=passed,
            course_completed=course_completed,
            feedback=feedback,
            certificate_code=certificate_code,
            certifiable=certifiable,
            question_results=results,
        )
