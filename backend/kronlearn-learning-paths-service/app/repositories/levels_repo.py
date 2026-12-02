"""Repositorio de Cursos, Niveles, Preguntas y Progreso."""

from sqlalchemy.orm import Session, joinedload

from app.models.level import (
    Course,
    CourseLevel,
    LevelQuestion,
    UserCourseCompletion,
    UserLevelProgress,
)
from app.schemas.level import CourseCreateIn


class LevelsRepository:
    @staticmethod
    def create_course(db: Session, user_ref: str, data: CourseCreateIn) -> Course:
        course = Course(user_ref=user_ref, topic=data.topic, title=data.title, description=data.description)
        for lvl_in in data.levels:
            lvl = CourseLevel(
                order_index=lvl_in.order_index,
                title=lvl_in.title,
                learning_objectives=lvl_in.learning_objectives,
                passing_threshold=lvl_in.passing_threshold,
                rubric_id=lvl_in.rubric_id,
            )
            for q_in in lvl_in.questions:
                lvl.questions.append(
                    LevelQuestion(
                        prompt=q_in.prompt,
                        options=q_in.options,
                        correct_option=q_in.correct_option,
                        explanation=q_in.explanation,
                    )
                )
            course.levels.append(lvl)
        db.add(course)
        db.commit()
        db.refresh(course)
        return course

    @staticmethod
    def list_courses_for_user(db: Session, user_ref: str) -> list[Course]:
        return (
            db.query(Course)
            .options(joinedload(Course.levels))
            .filter(Course.user_ref == user_ref)
            .order_by(Course.created_at.desc())
            .all()
        )

    @staticmethod
    def get_level_with_questions(db: Session, level_id: str) -> CourseLevel | None:
        return (
            db.query(CourseLevel)
            .options(joinedload(CourseLevel.questions), joinedload(CourseLevel.course).joinedload(Course.levels))
            .filter(CourseLevel.id == level_id)
            .first()
        )

    @staticmethod
    def get_user_progress_map(db: Session, user_ref: str) -> dict[str, UserLevelProgress]:
        rows = db.query(UserLevelProgress).filter(UserLevelProgress.user_ref == user_ref).all()
        return {r.level_id: r for r in rows}

    @staticmethod
    def upsert_level_progress(
        db: Session,
        user_ref: str,
        course_id: str,
        level_id: str,
        score: float,
        passed: bool,
        feedback: str,
    ) -> UserLevelProgress:
        existing = (
            db.query(UserLevelProgress)
            .filter(UserLevelProgress.user_ref == user_ref, UserLevelProgress.level_id == level_id)
            .first()
        )
        status_val = "completed" if passed else "in_progress"
        if existing:
            existing.score = max(existing.score, score) if existing.passed else score
            existing.passed = existing.passed or passed
            existing.status = "completed" if existing.passed else status_val
            existing.feedback = feedback
            db.commit()
            db.refresh(existing)
            return existing

        row = UserLevelProgress(
            user_ref=user_ref,
            course_id=course_id,
            level_id=level_id,
            status=status_val,
            score=score,
            passed=passed,
            feedback=feedback,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row

    @staticmethod
    def get_or_create_course_completion(
        db: Session, user_ref: str, course_id: str, certificate_code: str | None = None
    ) -> tuple[UserCourseCompletion, bool]:
        existing = (
            db.query(UserCourseCompletion)
            .filter(UserCourseCompletion.user_ref == user_ref, UserCourseCompletion.course_id == course_id)
            .first()
        )
        if existing:
            if certificate_code and not existing.certificate_code:
                existing.certificate_code = certificate_code
                db.commit()
                db.refresh(existing)
            return existing, False

        row = UserCourseCompletion(
            user_ref=user_ref,
            course_id=course_id,
            certificate_code=certificate_code,
        )
        db.add(row)
        db.commit()
        db.refresh(row)
        return row, True
