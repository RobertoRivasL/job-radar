"""Bridge: only evaluate offers with a verified, prebuilt LLM payload.
Never fabricate scores or evidence from keywords.
"""
from __future__ import annotations
import json
from pathlib import Path
from location_filter import process_offers
from llm_extractor import extract_requirements
from cv_evidence_verifier import verify_cv_evidence
from queue_report import write_queue_report


def evaluate_eligible_offers(offers, cv_master, evaluator):
    queues = process_offers(offers)
    evaluated = []
    pending = list(queues['verificar'])
    for offer in queues['continuar']:
        payload = offer.get('evaluacion_llm')
        if not isinstance(payload, dict):
            try:
                extracted = extract_requirements(offer)
                verification = verify_cv_evidence(extracted, cv_master)
                pending.append({**offer, 'requisitos_extraidos_llm': extracted, 'verificacion_cv': verification, 'motivo_integracion': 'Requisitos extraidos; falta contraste verificable contra cv_master y construccion de payload para evaluate_offer'})
            except Exception as exc:
                pending.append({**offer, 'motivo_integracion': f'Extraccion LLM pendiente: {type(exc).__name__}: {exc}'})
            continue
        try:
            response = evaluator(payload, cv_master)
            result = response.model_dump(mode='json') if hasattr(response, 'model_dump') else response
            evaluated.append({'oferta': offer, 'evaluacion': result})
        except Exception as exc:
            pending.append({**offer, 'motivo_integracion': f'Error de evaluacion: {type(exc).__name__}: {exc}'})
    return {'evaluadas': evaluated, 'verificar': pending, 'descartar': queues['descartar']}


def main():
    from evaluate_offer import evaluate_offer
    root = Path(__file__).resolve().parents[3]
    offers = json.loads((root/'data'/'ofertas_getonboard_normalizadas.json').read_text(encoding='utf-8-sig'))
    cv_master = json.loads((root/'data'/'cv_master.json').read_text(encoding='utf-8-sig'))
    result = evaluate_eligible_offers(offers, cv_master, evaluate_offer)
    write_queue_report(result, root/'data')
    for key, name in [('evaluadas','ofertas_evaluadas.json'),('verificar','ofertas_verificar.json'),('descartar','ofertas_descartar.json')]:
        (root/'data'/name).write_text(json.dumps(result[key], ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'{key}: {len(result[key])}')

if __name__ == '__main__':
    main()
