from pydantic import BaseModel, Field


class PointsAddIn(BaseModel):
    points: int = Field(..., ge=-1_000_000, le=1_000_000, description="Cantidad de puntos (+/-)")
    target_user_ref: str | None = Field(default=None, max_length=128, description="Usuario destino opcional")


class PointsAddOut(BaseModel):
    user_ref: str
    delta_points: int
    total_points: int


class UserPointsOut(BaseModel):
    user_ref: str
    total_points: int
