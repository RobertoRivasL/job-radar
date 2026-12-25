import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'/'services'))
from location_evaluation_pipeline import evaluate_eligible_offers

def test_only_verified_payload_reaches_evaluator():
    calls=[]
    def evaluator(payload,cv):
        calls.append(payload)
        return {'decision':'revisar'}
    offers=[
        {'modalidad':'presencial','ubicacion_pais':'Chile','evaluacion_llm':{'track_id':'tech_b2b'}},
        {'modalidad':'presencial','ubicacion_pais':'Chile'},
        {'remoto':True,'evaluacion_llm':{'track_id':'tech_b2b'}},
        {'modalidad':'presencial','ubicacion_pais':'México','evaluacion_llm':{'track_id':'tech_b2b'}},
    ]
    result=evaluate_eligible_offers(offers,{},evaluator)
    assert len(calls)==1
    assert len(result['evaluadas'])==1
    assert len(result['verificar'])==2
    assert len(result['descartar'])==1
