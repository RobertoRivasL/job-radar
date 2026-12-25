import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'/'services'))
from cv_evidence_verifier import verify_cv_evidence

def test_literal_match_has_path_but_not_automatic_compliance():
    cv={'experiencia':[{'descripcion':'Gestión de flotas y control operacional'}]}
    extraction={'requisitos':[{'texto':'gestión de flotas','tipo':'excluyente'}]}
    result=verify_cv_evidence(extraction,cv)
    item=result['requisitos_verificados'][0]
    assert item['estado']=='coincidencia_textual_pendiente_revision'
    assert item['evidencias_cv'][0]['ruta_cv']=='$.experiencia[0].descripcion'
    assert result['evaluacion_completa'] is False

def test_absence_is_not_incompliance():
    result=verify_cv_evidence({'requisitos':[{'texto':'HubSpot','tipo':'excluyente'}]}, {'experiencia':'Ventas B2B'})
    assert result['requisitos_verificados'][0]['estado']=='no_acreditado'

def test_no_substring_false_positive():
    result=verify_cv_evidence({'requisitos':[{'texto':'red'}]}, {'experiencia':'credenciales y redes'})
    assert result['requisitos_verificados'][0]['estado']=='no_acreditado'

def test_invalid_input():
    import pytest
    with pytest.raises(ValueError): verify_cv_evidence({'requisitos':'bad'}, {})
