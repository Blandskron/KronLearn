"""Lógica de progresión por curso, evaluación en servidor y emisión de certificados."""

from datetime import datetime, timezone
import logging

import httpx
from fastapi import HTTPException, status
from kronlearn_shared.contracts import CourseBlueprint, PointsAwardContract, PointsSourceLiteral, gamification_url
from kronlearn_shared.http import InternalServiceClient
from kronlearn_shared.observability import get_trace_id
from kronlearn_shared.orchestration import MIN_LESSONS_FOR_CERTIFICATE
from kronlearn_shared.security import AuthUser, resolve_internal_api_key
from sqlalchemy import inspect, text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.level import Course, CourseLevel, LevelQuestion
from app.repositories.levels_repo import LevelsRepository
from app.schemas.level import (
    CourseCreateIn,
    CourseTreeOut,
    EvaluateLevelIn,
    EvaluateLevelOut,
    LevelNodeOut,
    LevelSeedIn,
    QuestionSeedIn,
)

logger = logging.getLogger(__name__)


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
        return bank[: max(count, len(bank))]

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
        if not settings.ACTIVITIES_URL or not settings.IA_LEVELS_TOKEN:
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

        headers = cls._headers(api_key=settings.IA_LEVELS_TOKEN)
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
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail="El blueprint no contiene niveles para materializar",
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

        return LevelsRepository.create_course(
            db,
            user_ref,
            CourseCreateIn(
                topic=blueprint.topic,
                title=blueprint.title,
                description=blueprint.description,
                levels=levels_in,
            ),
        )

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
        """Calcula desbloqueo secuencial POR CURSO (nunca global)."""
        courses = LevelsRepository.list_courses_for_user(db, user_ref)
        for course in courses:
            cls.ensure_min_levels_for_course(db, course)
        progress_map = LevelsRepository.get_user_progress_map(db, user_ref)

        trees: list[CourseTreeOut] = []
        for course in courses:
            sorted_levels = sorted(course.levels, key=lambda item: item.order_index)
            previous_passed = True  # El nivel 1 de CADA curso siempre inicia desbloqueado
            nodes: list[LevelNodeOut] = []
            all_passed = bool(sorted_levels)

            for lvl in sorted_levels:
                prog = progress_map.get(lvl.id)
                passed = bool(prog and prog.passed)
                locked = not previous_passed
                nodes.append(
                    LevelNodeOut(
                        id=lvl.id,
                        order_index=lvl.order_index,
                        title=lvl.title,
                        passing_threshold=lvl.passing_threshold,
                        status=prog.status if prog else ("locked" if locked else "unlocked"),
                        passed=passed,
                        locked=locked,
                        score=prog.score if prog else None,
                    )
                )
                previous_passed = passed
                if not passed:
                    all_passed = False

            trees.append(
                CourseTreeOut(
                    course_id=course.id,
                    topic=course.topic,
                    title=course.title,
                    completed=all_passed,
                    levels=nodes,
                )
            )
        return trees

    @classmethod
    def _internal_api_key(cls, settings) -> str:
        return resolve_internal_api_key(
            getattr(settings, "INTERNAL_API_KEYS", ""),
            cls.SERVICE_NAME,
            legacy_token=getattr(settings, "IA_LEVELS_TOKEN", ""),
        )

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
    async def _verify_rubric_approval(
        cls,
        user: AuthUser,
        course: Course,
        avg_score: float,
        passed_levels: int,
        total_questions: int,
    ) -> tuple[bool, str]:
        """Solicita aprobación final de rúbrica al servicio de evaluación antes de emitir certificado."""
        if avg_score < 70.0:
            return (
                False,
                f"El promedio global del curso ({avg_score:.1f}%) no alcanza el umbral mínimo de certificación (70.0%).",
            )
        settings = get_settings()
        submission_summary = (
            f"Cierre de curso '{course.title}' sobre {course.topic}. "
            f"El estudiante completó y aprobó {passed_levels} lecciones estructuradas "
            f"con {total_questions} preguntas evaluadas y un promedio global de {avg_score:.1f}%. "
            f"Evidencia consolidada de comprensión conceptual, resolución práctica y transferencia aplicada."
        )
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                r = await client.post(
                    f"{settings.EVALUATION_URL}/api/v1/evaluation/evaluate-rubric",
                    json={
                        "course_id": course.id,
                        "module_id": "final-certification",
                        "level_id": course.levels[-1].id if course.levels else "final",
                        "topic": course.topic,
                        "submission_text": submission_summary,
                    },
                    headers=cls._headers(token=user.raw_token, api_key=cls._internal_api_key(settings)),
                )
                if r.status_code in (200, 201):
                    data = r.json()
                    approved = bool(data.get("objective_met") or data.get("passed"))
                    summary = str(data.get("personalized_feedback") or data.get("feedback_summary") or "")
                    return approved, summary
                logger.warning("Revisión de rúbrica devolvió HTTP %s: %s", r.status_code, r.text[:200])
        except Exception as exc:
            logger.warning("No se pudo verificar aprobación de rúbrica: %s", exc)
        return False, "No se obtuvo aprobación de la evaluación de rúbrica."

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
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="No tienes acceso a este nivel")
        progress_map = LevelsRepository.get_user_progress_map(db, user_ref)
        for prior in level.course.levels:
            if prior.order_index < level.order_index:
                prior_prog = progress_map.get(prior.id)
                if not (prior_prog and prior_prog.passed):
                    raise HTTPException(
                        status_code=status.HTTP_403_FORBIDDEN,
                        detail="Nivel bloqueado: completa los niveles anteriores primero",
                    )
        return progress_map

    @classmethod
    async def evaluate_level(cls, db: Session, user: AuthUser, payload: EvaluateLevelIn) -> EvaluateLevelOut:
        """Evalúa respuestas contra la clave real almacenada en BD (nunca del cliente)."""
        settings = get_settings()
        level: CourseLevel | None = LevelsRepository.get_level_with_questions(db, payload.level_id)
        if not level:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Nivel no encontrado")
        prior_progress_map = cls.ensure_level_accessible(db, user.user_ref, level)
        if not level.questions:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="El nivel no tiene preguntas")

        key_by_qid = {q.id: q.correct_option.strip().upper() for q in level.questions}
        submitted_by_qid: dict[str, str] = {}
        for ans in payload.answers:
            if ans.question_id in submitted_by_qid:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="No se permiten respuestas duplicadas para la misma pregunta",
                )
            submitted_by_qid[ans.question_id] = ans.selected_option.strip().upper()

        correct_count = sum(
            1 for qid, expected in key_by_qid.items() if submitted_by_qid.get(qid) == expected
        )

        score = round((correct_count / len(level.questions)) * 100.0, 2)
        passed = score >= level.passing_threshold
        was_already_passed = bool(prior_progress_map.get(level.id) and prior_progress_map[level.id].passed)
        feedback = (
            f"¡Nivel '{level.title}' superado con {score:.1f}%!"
            if passed
            else f"Obtuviste {score:.1f}% (requerido: {level.passing_threshold:.1f}%). Repasa y vuelve a intentarlo."
        )

        LevelsRepository.upsert_level_progress(
            db=db,
            user_ref=user.user_ref,
            course_id=level.course_id,
            level_id=level.id,
            score=score,
            passed=passed,
            feedback=feedback,
        )

        if passed and not was_already_passed:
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
        if course_completed:
            is_blueprint_course = any(lvl.rubric_id for lvl in level.course.levels)
            meets_cert_policy = True
            rubric_note = ""

            if is_blueprint_course:
                total_levels = len(level.course.levels)
                level_q_counts = [
                    db.query(LevelQuestion).filter(LevelQuestion.level_id == lvl.id).count()
                    for lvl in level.course.levels
                ]
                min_q_in_course = min(level_q_counts) if level_q_counts else 0
                if total_levels < cls.MIN_LEVELS_FOR_CERTIFICATE or min_q_in_course < cls.MIN_QUESTIONS_PER_LEVEL:
                    meets_cert_policy = False
                    rubric_note = (
                        f" Para obtener certificado se requieren al menos {cls.MIN_LEVELS_FOR_CERTIFICATE} lecciones "
                        f"de {cls.MIN_QUESTIONS_PER_LEVEL} preguntas cada una."
                    )
                else:
                    scores = [
                        float(progress_map[lvl.id].score)
                        for lvl in level.course.levels
                        if lvl.id in progress_map
                    ]
                    avg_score = sum(scores) / len(scores) if scores else score
                    rubric_approved, rubric_summary = await cls._verify_rubric_approval(
                        user=user,
                        course=level.course,
                        avg_score=avg_score,
                        passed_levels=total_levels,
                        total_questions=sum(level_q_counts),
                    )
                    if not rubric_approved:
                        meets_cert_policy = False
                        rubric_note = (
                            f" Certificado pendiente de aprobación de rúbrica. {rubric_summary}".rstrip()
                        )

            if meets_cert_policy:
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
                if not completion.certificate_code:
                    certificate_code = await cls._issue_certificate(
                        user,
                        level.course,
                        evaluation_score=avg_score if "avg_score" in locals() else score,
                    )
                    if certificate_code:
                        LevelsRepository.get_or_create_course_completion(
                            db, user.user_ref, level.course_id, certificate_code=certificate_code
                        )
                else:
                    certificate_code = completion.certificate_code
            elif rubric_note:
                feedback = f"{feedback}{rubric_note}"

        return EvaluateLevelOut(
            level_id=level.id,
            course_id=level.course_id,
            score=score,
            threshold=level.passing_threshold,
            passed=passed,
            course_completed=course_completed,
            feedback=feedback,
            certificate_code=certificate_code,
        )
