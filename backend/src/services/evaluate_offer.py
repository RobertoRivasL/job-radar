from __future__ import annotations

import json
from pathlib import Path
from typing import Literal, Optional
from pydantic import BaseModel, ConfigDict, Field, model_validator

EstadoRequisito = Literal["cumplido", "no_acreditado", "incumplido", "no_evaluable"]
DecisionFinal = Literal[
    "Prioridad alta",
    "Recomendar postulación",
    "Revisar",
    "Prioridad baja",
    "Descartar",
    "Pendiente de verificación",
    "Evaluación incompleta",
]

class RequisitoEvaluado(BaseModel):
    model_config = ConfigDict(strict=True)
    requisito: str
    estado: EstadoRequisito
    evidencia_cv: Optional[str] = None

class PuntajesCriterio(BaseModel):
    model_config = ConfigDict(strict=True)
    experiencia_laboral: float = Field(ge=0, le=100)
    competencias_tecnicas: float = Field(ge=0, le=100)
    responsabilidades_cargo: float = Field(ge=0, le=100)
    formacion_certificaciones: float = Field(ge=0, le=100)
    ubicacion_modalidad: float = Field(ge=0, le=100)

class LLMEvaluationInput(BaseModel):
    model_config = ConfigDict(strict=True)
    track_id: str
    track_nombre: str
    archivo_pdf: str
    justificacion_track: str
    confianza_evaluacion: float = Field(ge=0, le=100)
    puntajes_por_criterio: PuntajesCriterio
    requisitos_excluyentes: list[RequisitoEvaluado] = Field(default_factory=list)
    requisitos_deseables: list[RequisitoEvaluado] = Field(default_factory=list)
    requisitos_transferibles: list[RequisitoEvaluado] = Field(default_factory=list)
    requisitos_sin_evidencia: list[str] = Field(default_factory=list)
    palabras_clave_oferta: list[str] = Field(default_factory=list)
    mensaje_postulacion: str

    @model_validator(mode="after")
    def validar_largo_mensaje(self) -> "LLMEvaluationInput":
        if len(self.mensaje_postulacion.split()) > 120:
            raise ValueError("mensaje_postulacion no puede superar 120 palabras.")
        return self

class EvaluationResult(BaseModel):
    model_config = ConfigDict(strict=True)
    track_id: str
    track_nombre: str
    archivo_pdf: str
    porcentaje_calce: float = Field(ge=0, le=100)
    confianza_evaluacion: float = Field(ge=0, le=100)
    decision: DecisionFinal
    motivo_decision: str
    excluyentes_incumplidos: list[str]
    excluyentes_no_acreditados: list[str]
    mensaje_postulacion: str

def load_weights(config_path: Optional[Path] = None) -> dict:
    if config_path is None:
        config_path = Path(__file__).resolve().parents[2] / "config" / "matching_weights.json"
    with open(config_path, "r", encoding="utf-8") as f:
        return json.load(f)

def evaluate_offer(
    llm_output: dict,
    cv_master: dict,
    weights_config: Optional[dict] = None,
    min_confianza: float = 50.0,
) -> EvaluationResult:
    data = LLMEvaluationInput.model_validate(llm_output)
    tracks = {t["id"]: t for t in cv_master.get("tracks", [])}

    if data.track_id not in tracks:
        raise ValueError(f"track_id inválido: {data.track_id}")
    expected_pdf = tracks[data.track_id].get("archivo_pdf")
    if expected_pdf and data.archivo_pdf != expected_pdf:
        raise ValueError(f"archivo_pdf no coincide con el track {data.track_id}: {data.archivo_pdf}")

    cfg = weights_config or load_weights()
    w = cfg["default"]
    u = cfg["umbrales"]
    p = data.puntajes_por_criterio

    score = round(
        p.experiencia_laboral * w["experiencia_laboral"]
        + p.competencias_tecnicas * w["competencias_tecnicas"]
        + p.responsabilidades_cargo * w["responsabilidades_cargo"]
        + p.formacion_certificaciones * w["formacion_certificaciones"]
        + p.ubicacion_modalidad * w["ubicacion_modalidad"],
        2,
    )

    incumplidos = [r.requisito for r in data.requisitos_excluyentes if r.estado == "incumplido"]
    no_acreditados = [r.requisito for r in data.requisitos_excluyentes if r.estado == "no_acreditado"]

    if data.confianza_evaluacion < min_confianza:
        decision: DecisionFinal = "Evaluación incompleta"
        motivo = f"Confianza insuficiente ({data.confianza_evaluacion}% < {min_confianza}%)."
    elif incumplidos:
        decision = "Descartar"
        motivo = f"Requisito(s) excluyente(s) incumplido(s): {', '.join(incumplidos)}."
    elif no_acreditados:
        decision = "Pendiente de verificación"
        motivo = f"Requisito(s) excluyente(s) sin evidencia en CV: {', '.join(no_acreditados)}."
    elif score >= u["prioridad_alta"]:
        decision = "Prioridad alta"
        motivo = f"Alto calce ponderado ({score}%) con requisitos excluyentes acreditados."
    elif score >= u["recomendar_postulacion"]:
        decision = "Recomendar postulación"
        motivo = f"Buen calce ponderado ({score}%)."
    elif score >= u["revisar"]:
        decision = "Revisar"
        motivo = f"Calce intermedio ({score}%); conviene revisar manualmente."
    elif score >= u["prioridad_baja"]:
        decision = "Prioridad baja"
        motivo = f"Calce bajo ({score}%)."
    else:
        decision = "Descartar"
        motivo = f"Calce insuficiente ({score}%)."

    return EvaluationResult(
        track_id=data.track_id,
        track_nombre=data.track_nombre,
        archivo_pdf=data.archivo_pdf,
        porcentaje_calce=score,
        confianza_evaluacion=data.confianza_evaluacion,
        decision=decision,
        motivo_decision=motivo,
        excluyentes_incumplidos=incumplidos,
        excluyentes_no_acreditados=no_acreditados,
        mensaje_postulacion=data.mensaje_postulacion,
    )
