from pydantic import BaseModel, Field
from typing import List

class PlanInterpretation(BaseModel):
    nombre_plan: str = Field(..., description="Nombre del plan analizado.")
    resumen_interpretacion: str = Field(..., description="Resumen estratégico orientado a Directores de Producto y Marketing, destacando propuesta de valor y posicionamiento.")

class BatchPlanInterpretation(BaseModel):
    interpretaciones: List[PlanInterpretation] = Field(..., description="Lista de interpretaciones simplificadas.")
