import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "services"))

from evaluate_offer import evaluate_offer

CV_MOCK = {
    "tracks": [
        {
            "id": "operaciones_flota",
            "archivo_pdf": "data/cvs_raw/cv_operaciones_flota.pdf",
        }
    ]
}

def base_payload():
    return {
        "track_id": "operaciones_flota",
        "track_nombre": "Jefe, Supervisor y Gerente de Operaciones",
        "archivo_pdf": "data/cvs_raw/cv_operaciones_flota.pdf",
        "justificacion_track": "Experiencia en operaciones y flota.",
        "confianza_evaluacion": 90.0,
        "puntajes_por_criterio": {
            "experiencia_laboral": 85.0,
            "competencias_tecnicas": 80.0,
            "responsabilidades_cargo": 90.0,
            "formacion_certificaciones": 80.0,
            "ubicacion_modalidad": 100.0,
        },
        "requisitos_excluyentes": [
            {"requisito": "Ingeniería", "estado": "cumplido", "evidencia_cv": "PUCV"}
        ],
        "requisitos_deseables": [],
        "requisitos_transferibles": [],
        "requisitos_sin_evidencia": [],
        "palabras_clave_oferta": ["KPIs", "Operaciones"],
        "mensaje_postulacion": "Estimados, adjunto mi CV para el cargo de Jefe de Operaciones.",
    }

def test_alto_calce():
    res = evaluate_offer(base_payload(), CV_MOCK)
    assert res.decision == "Prioridad alta"
    assert res.porcentaje_calce == 85.5

def test_bajo_calce():
    p = base_payload()
    p["puntajes_por_criterio"] = {k: 30.0 for k in p["puntajes_por_criterio"]}
    res = evaluate_offer(p, CV_MOCK)
    assert res.decision == "Descartar"
    assert res.porcentaje_calce == 30.0

def test_excluyente_incumplido():
    p = base_payload()
    p["requisitos_excluyentes"] = [{"requisito": "Licencia A5", "estado": "incumplido"}]
    res = evaluate_offer(p, CV_MOCK)
    assert res.decision == "Descartar"
    assert "Licencia A5" in res.excluyentes_incumplidos

def test_excluyente_no_acreditado():
    p = base_payload()
    p["requisitos_excluyentes"] = [{"requisito": "Certificación ISO", "estado": "no_acreditado"}]
    res = evaluate_offer(p, CV_MOCK)
    assert res.decision == "Pendiente de verificación"
    assert "Certificación ISO" in res.excluyentes_no_acreditados

def test_oferta_incompleta():
    p = base_payload()
    p["confianza_evaluacion"] = 35.0
    res = evaluate_offer(p, CV_MOCK)
    assert res.decision == "Evaluación incompleta"
