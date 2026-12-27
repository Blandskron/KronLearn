"""Errores de dominio con código legible por máquina (`detail.code`) para el frontend y otros servicios."""

from fastapi import HTTPException


def problem(status_code: int, code: str, message: str, headers: dict[str, str] | None = None) -> HTTPException:
    return HTTPException(status_code=status_code, detail={"code": code, "message": message}, headers=headers)
