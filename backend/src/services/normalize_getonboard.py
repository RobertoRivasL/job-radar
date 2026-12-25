from __future__ import annotations

import html
import json
import re
from pathlib import Path
from typing import Any

# Solo se mapean IDs confirmados; los desconocidos quedan como "desconocida"
CONFIRMED_MODALITY_IDS: dict[int, str] = {}

REMOTE_MODALITY_MAP: dict[str, str] = {
    "hybrid": "hibrido",
    "hibrido": "hibrido",
    "remote": "remoto",
    "remote_local": "remoto",
    "fully_remote": "remoto",
    "no_remote": "presencial",
    "local": "presencial",
    "onsite": "presencial",
    "on_site": "presencial",
    "on-site": "presencial",
}


def is_remote(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"true", "yes", "si", "sí", "1"}
    return False


def strip_html(raw: str | None) -> str:
    if not raw:
        return ""
    text = re.sub(r"<br\s*/?>|</p>|</li>|</div>", "\n", raw, flags=re.IGNORECASE)
    text = re.sub(r"<[^>]+>", " ", text)
    text = html.unescape(text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n\s*\n+", "\n", text)
    return text.strip()


def normalize_modality(
    raw_modality: Any,
    remoto_flag: Any,
    remote_modality: Any = None,
) -> tuple[str, str]:
    """Devuelve (modalidad_normalizada, fuente_modalidad)."""
    if isinstance(remote_modality, str) and remote_modality.strip():
        key = remote_modality.strip().lower()
        if key in REMOTE_MODALITY_MAP:
            return REMOTE_MODALITY_MAP[key], f"remote_modality:{key}"
        return "desconocida", f"remote_modality_sin_mapear:{key}"

    remoto_bool = is_remote(remoto_flag)

    if isinstance(raw_modality, dict):
        data = raw_modality.get("data")
        mod_id = data.get("id") if isinstance(data, dict) else None
        if isinstance(mod_id, int) and mod_id in CONFIRMED_MODALITY_IDS:
            return CONFIRMED_MODALITY_IDS[mod_id], f"modality_id:{mod_id}"
        if remoto_bool:
            return "remoto", "remoto_flag:true"
        return "desconocida", f"modality_id_sin_mapear:{mod_id}"

    if isinstance(raw_modality, str) and raw_modality.strip():
        return raw_modality.strip().lower(), "modality_str"

    if remoto_bool:
        return "remoto", "remoto_flag:true"

    return "desconocida", "sin_dato"


def _extract_single_value(items: Any) -> str | None:
    if isinstance(items, list):
        clean = [str(x).strip() for x in items if x and str(x).strip()]
        if len(clean) == 1:
            return clean[0]
    return None


def normalize_offer(offer: dict[str, Any]) -> dict[str, Any]:
    raw_modality = offer.get("modalidad")
    raw_remote_modality = offer.get("remote_modality")
    raw_desc = offer.get("descripcion") or ""
    remoto_bool = is_remote(offer.get("remoto"))

    modalidad_norm, fuente_mod = normalize_modality(
        raw_modality, remoto_bool, raw_remote_modality
    )
    desc_limpia = strip_html(raw_desc)

    countries = offer.get("countries")
    cities = offer.get("location_cities")
    remote_zone = offer.get("remote_zone")

    countries_clean = [
        c for c in countries
        if isinstance(c, str)
        and c.strip()
        and c.strip().lower() != "remote"
    ] if isinstance(countries, list) else []

    ubicacion_pais = offer.get("ubicacion_pais") or _extract_single_value(countries_clean)
    ubicacion_ciudad = offer.get("ubicacion_ciudad") or _extract_single_value(cities)

    fuentes_ub = []
    if offer.get("ubicacion_pais"):
        fuentes_ub.append("ubicacion_pais_existente")
    elif _extract_single_value(countries):
        fuentes_ub.append("countries_unico_por_confirmar")
    if _extract_single_value(cities):
        fuentes_ub.append("location_cities_unico")
    if remote_zone:
        fuentes_ub.append("remote_zone_presente")
    fuente_ubicacion = ", ".join(fuentes_ub) if fuentes_ub else "no_estructurada_en_origen"

    # No se copia countries a paises_permitidos_remoto para no confundir sede con elegibilidad remota
    paises_remoto = offer.get("paises_permitidos_remoto") or []

    # Se mantiene requiere_verificacion_ubicacion con su significado original
    requiere_verificacion = not bool(ubicacion_pais or paises_remoto)

    return {
        **offer,
        "modalidad_original": raw_modality,
        "modalidad": modalidad_norm,
        "remoto": remoto_bool,
        "fuente_modalidad": fuente_mod,
        "descripcion_html": raw_desc,
        "descripcion": desc_limpia,
        "ubicacion_pais": ubicacion_pais,
        "ubicacion_ciudad": ubicacion_ciudad,
        "paises_permitidos_remoto": paises_remoto,
        "lista_paises_exhaustiva": offer.get("lista_paises_exhaustiva", False),
        "fuente_ubicacion": fuente_ubicacion,
        "requiere_verificacion_ubicacion": requiere_verificacion,
        "ubicacion_estructurada_disponible": bool(ubicacion_pais or ubicacion_ciudad or paises_remoto),
    }


def main() -> None:
    root = Path(__file__).resolve().parents[3]
    in_path = root / "data" / "ofertas_getonboard.json"
    out_path = root / "data" / "ofertas_getonboard_normalizadas.json"

    offers = json.loads(in_path.read_text(encoding="utf-8-sig"))
    if not isinstance(offers, list):
        raise ValueError("El archivo ofertas_getonboard.json debe contener una lista de ofertas.")

    normalizadas = [normalize_offer(o) for o in offers]
    out_path.write_text(json.dumps(normalizadas, ensure_ascii=False, indent=2), encoding="utf-8")

    ids: dict[str, int] = {}
    con_ubicacion = sum(1 for o in normalizadas if o["ubicacion_estructurada_disponible"])
    desconocidas = sum(1 for o in normalizadas if o["modalidad"] == "desconocida")
    con_remote_zone = sum(1 for o in normalizadas if o.get("remote_zone"))
    for o in normalizadas:
        key = o["fuente_modalidad"]
        ids[key] = ids.get(key, 0) + 1

    print(f"Normalizadas {len(normalizadas)} ofertas -> {out_path}")
    print(f"Con ubicacion estructurada: {con_ubicacion} | Modalidad desconocida: {desconocidas} | Con remote_zone: {con_remote_zone}")
    print("Resumen fuente_modalidad:", ids)


if __name__ == "__main__":
    main()
