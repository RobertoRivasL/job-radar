import sys
from pathlib import Path
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src" / "services"))
from location_filter import classify_location, process_offers


@pytest.mark.parametrize(
    "offer,expected",
    [
        ({"ubicacion_pais": "Chile", "ubicacion_ciudad": "Santiago", "modalidad": "presencial"}, "continuar_chile"),
        ({"modalidad": "remoto", "paises_permitidos_remoto": ["Chile", "Argentina", "Colombia"]}, "continuar_remoto_latam"),
        ({"modalidad": "remoto", "paises_permitidos_remoto": ["Chile", "Estados Unidos"]}, "continuar_remoto_internacional"),
        ({"remoto": True, "descripcion": "Must be located in the US."}, "descartar_remoto_solo_extranjero"),
        ({"remoto": True, "descripcion": "Must reside in Canada."}, "descartar_remoto_solo_extranjero"),
        ({"remoto": True, "descripcion": "AWS and Terraform experience."}, "verificar_ubicacion"),
        ({"ubicacion_pais": "México", "ubicacion_ciudad": "Morelia", "modalidad": "hibrido"}, "descartar_presencial_extranjero"),
        ({"ubicacion_pais": "Estados Unidos", "modalidad": "remoto", "acepta_chile_remoto": True}, "continuar_remoto_internacional"),
        ({"ubicacion_pais": "Estados Unidos", "ubicacion_ciudad": "Miami", "modalidad": "presencial", "descripcion": "Especialista en ChileCompra y Mercado Público."}, "descartar_presencial_extranjero"),
    ],
)
def test_escenarios_geograficos(offer, expected):
    result = classify_location(offer)
    assert result["elegibilidad"] == expected
    assert result["accion"] in {"continuar", "descartar", "verificar"}
    assert 0 <= result["confianza_ubicacion"] <= 100
    assert isinstance(result["evidencia_ubicacion"], list)


def test_remoto_false_como_texto():
    result = classify_location({"remoto": "False", "ubicacion_pais": "Chile"})
    assert result["elegibilidad"] == "continuar_chile"


def test_remoto_sin_elegibilidad_no_se_aprueba():
    result = classify_location({"remoto": True, "descripcion": "Fully remote position."})
    assert result["accion"] == "verificar"
    assert result["requiere_verificacion"] is True


def test_lista_completa_excluye_chile():
    result = classify_location({
        "modalidad": "remoto",
        "paises_permitidos_remoto": ["México", "Colombia"],
        "lista_paises_exhaustiva": True,
    })
    assert result["elegibilidad"] == "descartar_remoto_solo_extranjero"


def test_lista_incompleta_sin_chile_verifica():
    result = classify_location({
        "modalidad": "remoto",
        "paises_permitidos_remoto": ["México", "Colombia"],
        "lista_paises_exhaustiva": False,
    })
    assert result["elegibilidad"] == "verificar_ubicacion"
    assert result["requiere_verificacion"] is True


def test_pais_desconocido_sin_chile_verifica():
    result = classify_location({
        "modalidad": "remoto",
        "paises_permitidos_remoto": ["México", "Narnia"],
        "lista_paises_exhaustiva": True,
    })
    assert result["elegibilidad"] == "verificar_ubicacion"


def test_chile_con_pais_desconocido_verifica():
    result = classify_location({
        "modalidad": "remoto",
        "paises_permitidos_remoto": ["Chile", "Narnia"],
        "lista_paises_exhaustiva": False,
    })
    assert result["elegibilidad"] == "verificar_ubicacion"
    assert result["accion"] == "verificar"


def test_chile_con_pais_desconocido_lista_exhaustiva_verifica():
    result = classify_location({
        "modalidad": "remoto",
        "paises_permitidos_remoto": ["Chile", "Narnia"],
        "lista_paises_exhaustiva": True,
    })
    assert result["elegibilidad"] == "verificar_ubicacion"
    assert result["accion"] == "verificar"


def test_paises_internacionales_reconocidos():
    result = classify_location({
        "modalidad": "remoto",
        "paises_permitidos_remoto": ["Chile", "Brasil", "España"],
    })
    assert result["elegibilidad"] == "continuar_remoto_internacional"


def test_contradiccion_paises_vs_descripcion():
    result = classify_location({
        "modalidad": "remoto",
        "paises_permitidos_remoto": ["Chile", "Estados Unidos"],
        "descripcion": "Candidates must reside in Canada.",
    })
    assert result["elegibilidad"] == "verificar_ubicacion"
    assert result["accion"] == "verificar"


def test_remoto_desde_chile_explicito():
    result = classify_location({
        "modalidad": "remoto",
        "descripcion": "Posición 100% remoto desde Chile.",
    })
    assert result["elegibilidad"] == "continuar_remoto_internacional"
    assert result["accion"] == "continuar"


def test_frase_ambigua_remote_chile_verifica():
    result = classify_location({
        "modalidad": "remoto",
        "descripcion": "Experiencia trabajando con equipos remote Chile.",
    })
    assert result["elegibilidad"] == "verificar_ubicacion"


def test_process_offers_tres_colas():
    queues = process_offers([
        {"ubicacion_pais": "Chile", "modalidad": "presencial"},
        {"remoto": True, "descripcion": "Remote position."},
        {"ubicacion_pais": "México", "modalidad": "presencial"},
    ])
    assert len(queues["continuar"]) == 1
    assert len(queues["verificar"]) == 1
    assert len(queues["descartar"]) == 1
