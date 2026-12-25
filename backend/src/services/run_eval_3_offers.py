import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "backend" / "src" / "services"))

from evaluate_offer import evaluate_offer

cv_master = json.loads((ROOT / "data" / "cv_master.json").read_text(encoding="utf-8-sig"))

# 3 evaluaciones estructuradas (simulando la salida JSON de match_evaluator.md)
# Basadas estrictamente en la evidencia real de cv_master.json
evaluaciones_llm = [
    {
        "titulo_oferta": "1. Partners Distributors Sales Executive o KAM (Bsale - Morelia, MX)",
        "payload": {
            "track_id": "tech_b2b",
            "track_nombre": "Tech / Ventas B2B",
            "archivo_pdf": "data/cvs_raw/cv_tech_b2b.pdf",
            "justificacion_track": "Experiencia en canales de distribución, gestión de clientes corporativos y ventas B2B.",
            "confianza_evaluacion": 85.0,
            "puntajes_por_criterio": {
                "experiencia_laboral": 90.0,
                "competencias_tecnicas": 80.0,
                "responsabilidades_cargo": 85.0,
                "formacion_certificaciones": 85.0,
                "ubicacion_modalidad": 10.0,
            },
            "requisitos_excluyentes": [
                {"requisito": "Experiencia mínima de 2 años en ventas B2B o KAM", "estado": "cumplido", "evidencia_cv": "ROXI Computación, SGI Soluciones, Power Point SRL"},
                {"requisito": "Ubicación en Morelia, México", "estado": "incumplido", "evidencia_cv": "Residencia en Las Condes, Santiago, Chile"},
            ],
            "requisitos_deseables": [],
            "requisitos_transferibles": [
                {"requisito": "Gestión de canales y distribuidores", "estado": "cumplido", "evidencia_cv": "Primer Lugar en Ventas Intel Latinoamérica (2003)"},
            ],
            "requisitos_sin_evidencia": [],
            "palabras_clave_oferta": ["KAM", "ventas B2B", "distribuidores"],
            "mensaje_postulacion": "Cuento con amplia trayectoria en ventas B2B, gestión de canales y clientes corporativos en tecnología, alcanzando ventas cercanas a USD 1 millón mensual y el Primer Lugar en Ventas Intel en Latinoamérica.",
        },
    },
    {
        "titulo_oferta": "2. Account Executive SaaS B2B - Venta a Colegios (Lirmi - Santiago, CL)",
        "payload": {
            "track_id": "tech_b2b",
            "track_nombre": "Tech / Ventas B2B",
            "archivo_pdf": "data/cvs_raw/cv_tech_b2b.pdf",
            "justificacion_track": "Alineación directa con venta consultiva B2B de tecnología e instituciones educacionales.",
            "confianza_evaluacion": 80.0,
            "puntajes_por_criterio": {
                "experiencia_laboral": 85.0,
                "competencias_tecnicas": 65.0,
                "responsabilidades_cargo": 85.0,
                "formacion_certificaciones": 85.0,
                "ubicacion_modalidad": 100.0,
            },
            "requisitos_excluyentes": [
                {"requisito": "Mínimo 2 años cerrando ventas B2B con cuota propia", "estado": "cumplido", "evidencia_cv": "ROXI Computación, Power Point SRL, SGI Soluciones"},
                {"requisito": "Gestión de pipeline en HubSpot", "estado": "no_acreditado", "evidencia_cv": None},
            ],
            "requisitos_deseables": [
                {"requisito": "Experiencia en SaaS / EdTech", "estado": "cumplido", "evidencia_cv": "Implementación de infraestructura tecnológica para instituciones educacionales en SGI/ROXI"},
            ],
            "requisitos_transferibles": [],
            "requisitos_sin_evidencia": ["HubSpot"],
            "palabras_clave_oferta": ["SaaS", "B2B", "HubSpot", "venta consultiva"],
            "mensaje_postulacion": "Estimados, aporto experiencia en venta consultiva B2B y desarrollo de proyectos tecnológicos para instituciones educacionales. En ROXI Computación y SGI Soluciones lideré relaciones comerciales logrando crecimientos sobre el 40% en ventas.",
        },
    },
    {
        "titulo_oferta": "3. Senior Account Manager (Devsu - Chicago, IL)",
        "payload": {
            "track_id": "tech_b2b",
            "track_nombre": "Tech / Ventas B2B",
            "archivo_pdf": "data/cvs_raw/cv_tech_b2b.pdf",
            "justificacion_track": "Falso negativo del pre-score por idioma; en realidad calza en gestión de cuentas corporativas tecnológicas.",
            "confianza_evaluacion": 75.0,
            "puntajes_por_criterio": {
                "experiencia_laboral": 85.0,
                "competencias_tecnicas": 70.0,
                "responsabilidades_cargo": 85.0,
                "formacion_certificaciones": 85.0,
                "ubicacion_modalidad": 10.0,
            },
            "requisitos_excluyentes": [
                {"requisito": "5+ años en account management / tecnología", "estado": "cumplido", "evidencia_cv": "ROXI Computación, SGI Soluciones, Power Point SRL"},
                {"requisito": "Proficiency en Salesforce o HubSpot", "estado": "no_acreditado", "evidencia_cv": None},
            ],
            "requisitos_deseables": [],
            "requisitos_transferibles": [],
            "requisitos_sin_evidencia": ["Salesforce", "HubSpot"],
            "palabras_clave_oferta": ["account management", "technology", "CRM"],
            "mensaje_postulacion": "Aporto trayectoria liderando cuentas corporativas, relaciones ejecutivas y ventas tecnológicas de gran volumen, con inglés B2 y foco en crecimiento de ingresos.",
        },
    },
]

print("\nRESULTADOS DE EVALUACIÓN DETERMINISTA (evaluate_offer.py):")
print("=" * 80)
for item in evaluaciones_llm:
    print(f"\n>> {item['titulo_oferta']}")
    try:
        res = evaluate_offer(item["payload"], cv_master)
        print(f"   Track:     {res.track_id} ({res.archivo_pdf})")
        print(f"   Calce:     {res.porcentaje_calce}% | Confianza: {res.confianza_evaluacion}%")
        print(f"   Decisión:  {res.decision}")
        print(f"   Motivo:    {res.motivo_decision}")
        if res.excluyentes_incumplidos:
            print(f"   Incumpl.:  {res.excluyentes_incumplidos}")
        if res.excluyentes_no_acreditados:
            print(f"   Sin evid.: {res.excluyentes_no_acreditados}")
    except Exception as e:
        print(f"   ERROR de validación (revisa archivo_pdf en cv_master.json): {e}")
