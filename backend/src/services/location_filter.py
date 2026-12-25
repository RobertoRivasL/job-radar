from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path
from typing import Literal

Elegibilidad = Literal[
    "continuar_chile",
    "continuar_remoto_latam",
    "continuar_remoto_internacional",
    "descartar_presencial_extranjero",
    "descartar_remoto_solo_extranjero",
    "verificar_ubicacion",
]

COUNTRY_ALIASES = {
    "chile": "CL", "cl": "CL",
    "mexico": "MX", "mx": "MX",
    "estados unidos": "US", "united states": "US", "usa": "US", "us": "US",
    "canada": "CA", "ca": "CA",
    "colombia": "CO", "co": "CO",
    "argentina": "AR", "ar": "AR",
    "peru": "PE", "pe": "PE",
    "uruguay": "UY", "uy": "UY",
    "brasil": "BR", "brazil": "BR", "br": "BR",
    "espana": "ES", "spain": "ES", "es": "ES",
    "portugal": "PT", "pt": "PT",
    "reino unido": "GB", "united kingdom": "GB", "uk": "GB", "gb": "GB",
}

CHILE_CITIES = {"santiago", "valparaiso", "concepcion", "vina del mar", "las condes"}
FOREIGN_CITIES = {
    "morelia": "MX", "guadalajara": "MX",
    "bogota": "CO", "medellin": "CO", "cali": "CO",
    "chicago": "US", "dallas": "US", "miami": "US",
}

REMOTE_VALUES = {"true", "1", "si", "yes", "remote", "remoto"}
FALSE_VALUES = {"false", "0", "no", "presencial", "onsite", "on-site"}
HYBRID_VALUES = {"hibrido", "hybrid"}

FRASES_CHILE_INEQUIVOCAS = [
    "remoto desde chile",
    "remote from chile",
    "candidates based in chile",
    "trabajar desde chile",
]

RESTRICCIONES_EXTRANJERAS = [
    "authorization to work in the united states",
    "must be located in the us",
    "us only",
    "u.s. only",
    "must reside in the united states",
    "must reside in canada",
    "canada only",
    "must be located in canada",
]


def _norm(value: object) -> str:
    text = unicodedata.normalize("NFKD", str(value or "").casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"\s+", " ", text).strip()


def _country(value: object) -> str | None:
    return COUNTRY_ALIASES.get(_norm(value))


def _remote_flag(value: object) -> bool | None:
    if isinstance(value, bool):
        return value
    if value is None:
        return None
    text = _norm(value)
    if text in REMOTE_VALUES:
        return True
    if text in FALSE_VALUES or text in HYBRID_VALUES:
        return False
    return None


def _has_phrase(text: str, phrase: str) -> bool:
    return re.search(r"(?<!\w)" + re.escape(_norm(phrase)) + r"(?!\w)", text) is not None


def _result(estado: Elegibilidad, motivo: str, evidencia: list[str], confianza: int) -> dict:
    if estado.startswith("continuar_"):
        accion = "continuar"
    elif estado.startswith("descartar_"):
        accion = "descartar"
    else:
        accion = "verificar"
    return {
        "elegibilidad": estado,
        "accion": accion,
        "motivo_ubicacion": motivo,
        "confianza_ubicacion": confianza,
        "evidencia_ubicacion": evidencia,
        "requiere_verificacion": accion == "verificar",
    }


def classify_location(offer: dict) -> dict:
    descripcion = _norm(offer.get("descripcion"))
    modalidad = _norm(offer.get("modalidad"))
    remoto = _remote_flag(offer.get("remoto"))
    pais = _country(offer.get("ubicacion_pais"))
    ciudad = _norm(offer.get("ubicacion_ciudad"))
    lista_exhaustiva = offer.get("lista_paises_exhaustiva") is True

    permitidos_raw = offer.get("paises_permitidos_remoto")
    permitidos: set[str] = set()
    paises_desconocidos: list[str] = []
    if isinstance(permitidos_raw, list):
        for v in permitidos_raw:
            code = _country(v)
            if code:
                permitidos.add(code)
            elif str(v).strip():
                paises_desconocidos.append(str(v).strip())

    evidencia = []
    if pais:
        evidencia.append(f"País de ubicación: {pais}")
    if ciudad:
        evidencia.append(f"Ciudad: {ciudad}")
    if modalidad:
        evidencia.append(f"Modalidad: {modalidad}")
    if permitidos:
        tipo_lista = "exhaustiva" if lista_exhaustiva else "posiblemente incompleta"
        evidencia.append(f"Países remotos permitidos ({tipo_lista}): {sorted(permitidos)}")
    if paises_desconocidos:
        evidencia.append(f"Países no reconocidos en lista: {paises_desconocidos}")

    # 1. Modalidad sin bool() engañoso sobre strings
    if modalidad in {"remoto", "remote"}:
        es_remoto = True
    elif modalidad in {"presencial", "onsite", "on-site", "hibrido", "hybrid"}:
        es_remoto = False
    else:
        es_remoto = remoto

    # 2. Detectar restricciones extranjeras y contradicciones
    tiene_restriccion_ext = any(_has_phrase(descripcion, p) for p in RESTRICCIONES_EXTRANJERAS)
    if tiene_restriccion_ext:
        evidencia.append("Restricción explícita de residencia o autorización extranjera en descripción")

    if tiene_restriccion_ext and ("CL" in permitidos or offer.get("acepta_chile_remoto") is True):
        return _result(
            "verificar_ubicacion",
            "Contradicción entre elegibilidad de Chile y restricción extranjera en la descripción.",
            evidencia,
            50,
        )

    if tiene_restriccion_ext:
        if es_remoto is True:
            return _result(
                "descartar_remoto_solo_extranjero",
                "La oferta remota exige residencia o autorización laboral extranjera.",
                evidencia,
                95,
            )
        return _result(
            "verificar_ubicacion",
            "Existe una restricción extranjera; falta confirmar modalidad.",
            evidencia,
            80,
        )

    # 3. Trabajo presencial o híbrido
    if es_remoto is False:
        if pais == "CL":
            return _result("continuar_chile", "Trabajo presencial o híbrido ubicado en Chile.", evidencia, 95)
        if pais and pais != "CL":
            return _result("descartar_presencial_extranjero", "Trabajo presencial o híbrido ubicado fuera de Chile.", evidencia, 95)
        if ciudad in CHILE_CITIES:
            return _result("continuar_chile", "Ciudad laboral identificada en Chile.", evidencia, 85)
        if ciudad in FOREIGN_CITIES:
            return _result("descartar_presencial_extranjero", "Ciudad laboral identificada fuera de Chile.", evidencia, 85)
        return _result("verificar_ubicacion", "No se pudo confirmar la ubicación laboral.", evidencia, 40)

    # 4. Trabajo remoto
    if es_remoto is True:
        if paises_desconocidos:
            return _result(
                "verificar_ubicacion",
                "La lista contiene países no reconocidos que requieren revisión.",
                evidencia,
                40,
            )

        if permitidos:
            if "CL" not in permitidos:
                if not lista_exhaustiva:
                    return _result(
                        "verificar_ubicacion",
                        "La lista de países permitidos podría estar incompleta.",
                        evidencia,
                        60,
                    )
                return _result(
                    "descartar_remoto_solo_extranjero",
                    "Chile está excluido de la lista completa de países permitidos.",
                    evidencia,
                    95,
                )
            latam = {"CL", "MX", "CO", "AR", "PE", "UY", "BR"}
            if permitidos.issubset(latam):
                return _result("continuar_remoto_latam", "Chile está explícitamente permitido para trabajo remoto LATAM.", evidencia, 95)
            return _result("continuar_remoto_internacional", "Chile está explícitamente permitido para trabajo remoto internacional.", evidencia, 95)

        if offer.get("acepta_chile_remoto") is True or any(_has_phrase(descripcion, p) for p in FRASES_CHILE_INEQUIVOCAS):
            return _result(
                "continuar_remoto_internacional",
                "La oferta confirma contratación remota desde Chile.",
                evidencia + ["Acepta Chile: confirmado"],
                90,
            )

        return _result(
            "verificar_ubicacion",
            "La oferta es remota, pero no confirma elegibilidad desde Chile.",
            evidencia,
            50,
        )

    # 5. Modalidad desconocida
    return _result("verificar_ubicacion", "Modalidad o elegibilidad geográfica insuficiente.", evidencia, 30)


def process_offers(offers: list[dict]) -> dict:
    """Clasifica ofertas manteniendo el contrato del pipeline."""
    if not isinstance(offers, list):
        raise ValueError("Se esperaba una lista de ofertas.")

    queues = {
        "continuar": [],
        "verificar": [],
        "descartar": [],
    }
    for offer in offers:
        info = classify_location(offer)
        row = {**offer, **info}
        queues[info["accion"]].append(row)
    return queues


def main():
    root = Path(__file__).resolve().parents[3]
    in_path = root / "data" / "ofertas_getonboard.json"
    if not in_path.exists():
        raise FileNotFoundError(f"No se encontró {in_path}")

    out_path = root / "data" / "ofertas_ubicacion_filtradas.json"
    continuar_path = root / "data" / "ofertas_continuar.json"
    verificar_path = root / "data" / "ofertas_verificar.json"
    descartar_path = root / "data" / "ofertas_descartar.json"

    offers = json.loads(in_path.read_text(encoding="utf-8-sig"))
    if not isinstance(offers, list):
        raise ValueError("El archivo de ofertas debe contener una lista.")

    queues = process_offers(offers)
    solo_continuar = queues["continuar"]
    solo_verificar = queues["verificar"]
    solo_descartar = queues["descartar"]
    salida = solo_continuar + solo_verificar + solo_descartar

    out_path.write_text(json.dumps(salida, ensure_ascii=False, indent=2), encoding="utf-8")
    continuar_path.write_text(json.dumps(solo_continuar, ensure_ascii=False, indent=2), encoding="utf-8")
    verificar_path.write_text(json.dumps(solo_verificar, ensure_ascii=False, indent=2), encoding="utf-8")
    descartar_path.write_text(json.dumps(solo_descartar, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Procesadas {len(salida)} ofertas -> {out_path}")
    print(f"Cola continuar: {len(solo_continuar)} -> {continuar_path}")
    print(f"Cola verificar: {len(solo_verificar)} -> {verificar_path}")
    print(f"Cola descartar: {len(solo_descartar)} -> {descartar_path}")


if __name__ == "__main__":
    main()
