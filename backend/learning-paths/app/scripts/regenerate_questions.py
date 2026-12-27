"""Regenera las preguntas de respaldo de cursos de blueprint (pendiente del Ciclo 3, decisión D4).

Pide a evaluation las preguntas de los niveles que quedaron con plantillas y que nadie rindió. Los niveles ya
rendidos o aprobados conservan sus preguntas. Es idempotente; conviene correrlo cuando evaluation vuelva a
tener proveedor LLM tras una caída.

Uso (dentro del contenedor de levels): `python -m app.scripts.regenerate_questions [límite]`
"""

import asyncio
import logging
import sys

from app.db import session
from app.services.question_generation import QuestionRegenerator, generation_client


async def run(limit: int) -> dict[str, int]:
    try:
        with session.SessionLocal() as db:
            return await QuestionRegenerator.regenerate_pending(db, limit)
    finally:
        await generation_client.aclose()


def main(limit: int = 20) -> dict[str, int]:
    return asyncio.run(run(limit))


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print(main(int(sys.argv[1]) if len(sys.argv) > 1 else 20))
