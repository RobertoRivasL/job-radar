import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "services"))

from pre_score_offers import keyword_matches

def test_no_false_positives_substrings():
    assert not keyword_matches("red", "credenciales")
    assert not keyword_matches("red", "required")
    assert not keyword_matches("red", "redes")
    assert not keyword_matches("director", "directorio")

def test_valid_matches_and_accents():
    assert keyword_matches("sistema red", "Experiencia en Sistema RED")
    assert keyword_matches("transporte de pasajeros", "Gestión de transporte de pasajeros")
    assert keyword_matches("supply chain", "Experiencia en Supply Chain")
    assert keyword_matches("logística", "Gestion logistica integral")
