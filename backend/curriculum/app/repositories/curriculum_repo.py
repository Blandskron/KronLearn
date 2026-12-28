"""Repositorio de Cursos Diseñados, Revisiones y QuickTraining."""

import threading

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.curriculum import CourseBlueprintRecord, CurriculumReviewRecord, QuickTrainingRecord
from app.schemas.curriculum import QuickTrainingCreate, QuickTrainingUpdate

_SEED_LOCK = threading.Lock()


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


class CurriculumRepository:
    @staticmethod
    def save_blueprint(
        db: Session,
        user_ref: str,
        profile_id: str,
        topic: str,
        title: str,
        payload: dict,
        course_id: str | None = None,
    ) -> CourseBlueprintRecord:
        row = CourseBlueprintRecord(
            user_ref=user_ref,
            profile_id=profile_id,
            topic=topic,
            title=title,
            blueprint_payload=payload,
        )
        if course_id:
            row.id = course_id
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def list_user_blueprints(db: Session, user_ref: str, limit: int = 20, offset: int = 0) -> list[CourseBlueprintRecord]:
        return (
            db.query(CourseBlueprintRecord)
            .filter(CourseBlueprintRecord.user_ref == user_ref)
            .order_by(CourseBlueprintRecord.created_at.desc())
            .offset(offset)
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_blueprint_by_id(db: Session, course_id: str, user_ref: str) -> CourseBlueprintRecord | None:
        return (
            db.query(CourseBlueprintRecord)
            .filter(CourseBlueprintRecord.id == course_id, CourseBlueprintRecord.user_ref == user_ref)
            .first()
        )

    @staticmethod
    def delete_blueprint(db: Session, course_id: str, user_ref: str) -> bool:
        row = CurriculumRepository.get_blueprint_by_id(db, course_id, user_ref)
        if not row:
            return False
        db.delete(row)
        db.commit()
        return True

    @staticmethod
    def save_review(
        db: Session,
        level_id: str,
        user_ref: str,
        decision: str,
        reviewer_note: str | None,
        ai_feedback: dict,
    ) -> CurriculumReviewRecord:
        row = CurriculumReviewRecord(
            level_id=level_id,
            user_ref=user_ref,
            decision=decision,
            reviewer_note=reviewer_note,
            ai_feedback=ai_feedback,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def list_reviews(
        db: Session,
        *,
        level_id: str | None = None,
        user_ref: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> list[CurriculumReviewRecord]:
        q = db.query(CurriculumReviewRecord)
        if level_id:
            q = q.filter(CurriculumReviewRecord.level_id == level_id)
        if user_ref:
            q = q.filter(CurriculumReviewRecord.user_ref == user_ref)
        return q.order_by(CurriculumReviewRecord.created_at.desc()).offset(offset).limit(limit).all()

    @staticmethod
    def export_user_data(db: Session, user_ref: str) -> dict:
        blueprints = (
            db.query(CourseBlueprintRecord)
            .filter(CourseBlueprintRecord.user_ref == user_ref)
            .order_by(CourseBlueprintRecord.created_at.desc())
            .all()
        )
        reviews = (
            db.query(CurriculumReviewRecord)
            .filter(CurriculumReviewRecord.user_ref == user_ref)
            .order_by(CurriculumReviewRecord.created_at.desc())
            .all()
        )
        return {
            "user_ref": user_ref,
            "course_blueprints": [
                {
                    "id": b.id,
                    "profile_id": b.profile_id,
                    "topic": b.topic,
                    "title": b.title,
                    "blueprint_payload": b.blueprint_payload,
                    "created_at": b.created_at.isoformat(),
                }
                for b in blueprints
            ],
            "curriculum_reviews": [
                {
                    "id": r.id,
                    "level_id": r.level_id,
                    "decision": r.decision,
                    "reviewer_note": r.reviewer_note,
                    "ai_feedback": r.ai_feedback,
                    "created_at": r.created_at.isoformat(),
                }
                for r in reviews
            ],
        }

    @staticmethod
    def erase_user_data(db: Session, user_ref: str) -> dict[str, int]:
        deleted_blueprints = (
            db.query(CourseBlueprintRecord)
            .filter(CourseBlueprintRecord.user_ref == user_ref)
            .delete(synchronize_session=False)
        )
        deleted_reviews = (
            db.query(CurriculumReviewRecord)
            .filter(CurriculumReviewRecord.user_ref == user_ref)
            .delete(synchronize_session=False)
        )
        db.commit()
        return {
            "course_blueprints_deleted": int(deleted_blueprints or 0),
            "curriculum_reviews_deleted": int(deleted_reviews or 0),
        }


DEFAULT_QUICK_TRAININGS: list[dict[str, str]] = [
    {
        "topic": "Inteligencia Artificial",
        "title": "Aprendizaje Supervisado",
        "question": "¿Qué caracteriza principalmente al aprendizaje supervisado en Machine Learning?",
        "option_a": "Entrenar modelos con datos etiquetados para predecir resultados conocidos",
        "option_b": "Agrupar datos sin ningún tipo de etiqueta previa",
        "option_c": "Ejecutar reglas fijas escritas manualmente sin datos",
        "option_d": "Aumentar la memoria RAM del servidor automáticamente",
        "correct_option": "A",
    },
    {
        "topic": "Finanzas Personales",
        "title": "Regla 50/30/20",
        "question": "En la regla presupuestaria 50/30/20, ¿a qué se destina el 20% de los ingresos netos?",
        "option_a": "Gastos fijos esenciales como vivienda y alimentación",
        "option_b": "Ahorro, fondo de emergencia e inversión o pago de deudas",
        "option_c": "Entretenimiento y suscripciones opcionales",
        "option_d": "Impuestos indirectos sobre compras diarias",
        "correct_option": "B",
    },
    {
        "topic": "Programación",
        "title": "Complejidad Algorítmica",
        "question": "¿Qué complejidad temporal tiene la búsqueda binaria en un arreglo ordenado de tamaño n?",
        "option_a": "O(n²)",
        "option_b": "O(n)",
        "option_c": "O(log n)",
        "option_d": "O(1) en todos los casos",
        "correct_option": "C",
    },
    {
        "topic": "Pensamiento Crítico",
        "title": "Sesgo de Confirmación",
        "question": "¿En qué consiste el sesgo de confirmación al evaluar información?",
        "option_a": "Buscar y recordar solo evidencia que respalda nuestras creencias previas",
        "option_b": "Verificar cada fuente con al menos tres estudios independientes",
        "option_c": "Cambiar de opinión ante el primer argumento contrario",
        "option_d": "Usar únicamente datos estadísticos oficiales",
        "correct_option": "A",
    },
    {
        "topic": "Ciencia de Datos",
        "title": "Correlación vs Causalidad",
        "question": "Si dos variables muestran una correlación positiva de 0.92, ¿qué podemos concluir con certeza?",
        "option_a": "Que la primera variable causa directamente a la segunda",
        "option_b": "Que ambas variables son idénticas en unidades",
        "option_c": "Que una variable elimina el efecto de la otra",
        "option_d": "Que tienden a variar juntas, pero no prueba causalidad por sí sola",
        "correct_option": "D",
    },
    {
        "topic": "Comunicación Efectiva",
        "title": "Escucha Activa",
        "question": "¿Cuál es una práctica clave de la escucha activa en una conversación profesional?",
        "option_a": "Interrumpir rápidamente para ofrecer una solución inmediata",
        "option_b": "Parafrasear lo comprendido y hacer preguntas abiertas de aclaración",
        "option_c": "Revisar mensajes mientras la otra persona expone sus ideas",
        "option_d": "Responder únicamente con afirmaciones cerradas",
        "correct_option": "B",
    },
    {
        "topic": "Productividad",
        "title": "Técnica Pomodoro",
        "question": "¿Cuál es el objetivo principal de trabajar en bloques enfocados cortos con pausas breves?",
        "option_a": "Eliminar por completo la planificación semanal",
        "option_b": "Realizar múltiples tareas simultáneas en cada bloque",
        "option_c": "Mantener alta concentración reduciendo la fatiga mental y las distracciones",
        "option_d": "Evitar medir el tiempo invertido en cada proyecto",
        "correct_option": "C",
    },
    {
        "topic": "Lógica",
        "title": "Implicación Lógica",
        "question": "Si 'Si llueve, la calle se moja' es verdadero y la calle NO está mojada, ¿qué se deduce?",
        "option_a": "Está lloviendo intensamente",
        "option_b": "No es posible deducir nada",
        "option_c": "La calle se mojará en una hora",
        "option_d": "No está lloviendo (modus tollens)",
        "correct_option": "D",
    },
]


class QuickTrainingRepository:
    @staticmethod
    def count_active(db: Session) -> int:
        return db.query(QuickTrainingRecord).filter(QuickTrainingRecord.active.is_(True)).count()

    @classmethod
    def ensure_default_seeded(cls, db: Session) -> None:
        with _SEED_LOCK:
            if cls.count_active(db) > 0:
                return
            for item in DEFAULT_QUICK_TRAININGS:
                db.add(QuickTrainingRecord(**item, active=True))
            db.commit()

    @staticmethod
    def list_active(
        db: Session, topic: str | None = None, limit: int = 20, offset: int = 0
    ) -> list[QuickTrainingRecord]:
        q = db.query(QuickTrainingRecord).filter(QuickTrainingRecord.active.is_(True))
        if topic:
            q = q.filter(QuickTrainingRecord.topic.ilike(f"%{_escape_like(topic)}%", escape="\\"))
        return q.order_by(QuickTrainingRecord.created_at.desc()).offset(offset).limit(limit).all()

    @staticmethod
    def get_random_active(db: Session, topic: str | None = None) -> QuickTrainingRecord | None:
        q = db.query(QuickTrainingRecord).filter(QuickTrainingRecord.active.is_(True))
        if topic:
            q = q.filter(QuickTrainingRecord.topic.ilike(f"%{_escape_like(topic)}%", escape="\\"))
        return q.order_by(func.random()).first()

    @staticmethod
    def get_by_id(db: Session, training_id: str, *, include_inactive: bool = False) -> QuickTrainingRecord | None:
        q = db.query(QuickTrainingRecord).filter(QuickTrainingRecord.id == training_id)
        if not include_inactive:
            q = q.filter(QuickTrainingRecord.active.is_(True))
        return q.first()

    @staticmethod
    def create(db: Session, data: QuickTrainingCreate) -> QuickTrainingRecord:
        row = QuickTrainingRecord(
            topic=data.topic,
            title=data.title,
            question=data.question,
            option_a=data.option_a,
            option_b=data.option_b,
            option_c=data.option_c,
            option_d=data.option_d,
            correct_option=data.correct_option,
            active=True,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def update(db: Session, training_id: str, data: QuickTrainingUpdate) -> QuickTrainingRecord | None:
        row = QuickTrainingRepository.get_by_id(db, training_id, include_inactive=True)
        if not row:
            return None
        updates = data.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(row, field, value)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def deactivate(db: Session, training_id: str) -> bool:
        row = QuickTrainingRepository.get_by_id(db, training_id, include_inactive=False)
        if not row:
            return False
        row.active = False
        db.commit()
        return True
