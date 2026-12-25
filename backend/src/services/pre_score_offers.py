import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
CV_MASTER_PATH = ROOT / "data" / "cv_master.json"
OFFERS_PATH = ROOT / "data" / "ofertas_getonboard.json"
OUT_PATH = ROOT / "data" / "ofertas_pre_scored.json"


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", (text or "").casefold())
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    return re.sub(r"\s+", " ", text).strip()


def keyword_matches(keyword: str, text: str) -> bool:
    kw = normalize(keyword)
    txt = normalize(text)
    if not kw:
        return False
    pattern = r"(?<!\w)" + re.escape(kw).replace(r"\ ", r"\s+") + r"(?!\w)"
    return re.search(pattern, txt) is not None


def pre_score_offer(offer: dict, tracks: list[dict]) -> dict:
    haystack = f"{offer.get('titulo', '')} {offer.get('descripcion', '')}"
    best_track = None
    best_hits = []
    best_score = 0.0

    for track in tracks:
        kws = track.get("keywords", [])
        hits = [kw for kw in kws if keyword_matches(kw, haystack)]
        score = round((len(hits) / len(kws)) * 100, 1) if kws else 0.0
        if score > best_score:
            best_score = score
            best_track = track
            best_hits = hits

    return {
        "titulo": offer.get("titulo"),
        "categoria": offer.get("categoria"),
        "remoto": offer.get("remoto"),
        "url": offer.get("url"),
        "mejor_track": best_track["id"] if best_track else None,
        "archivo_pdf": best_track["archivo_pdf"] if best_track else None,
        "pre_score_keywords": best_score,
        "keywords_encontradas": best_hits,
        "requiere_evaluacion_completa": best_score > 0,
    }


def main():
    with open(CV_MASTER_PATH, "r", encoding="utf-8-sig") as f:
        cv_master = json.load(f)
    with open(OFFERS_PATH, "r", encoding="utf-8-sig") as f:
        offers = json.load(f)

    tracks = cv_master.get("tracks", [])
    results = [pre_score_offer(o, tracks) for o in offers]
    results.sort(key=lambda x: x["pre_score_keywords"], reverse=True)

    with open(OUT_PATH, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)

    print(f"\nEvaluadas {len(results)} ofertas -> guardado en {OUT_PATH}\n")
    print("TOP 10 OFERTAS (PRE-SCORE LIMPIO):")
    print("-" * 80)
    for i, r in enumerate(results[:10], 1):
        rem = "Remoto" if r["remoto"] else "Presencial/Híbrido"
        kws = ", ".join(r["keywords_encontradas"]) or "sin coincidencias exactas"
        print(f"{i:2d}. [{r['pre_score_keywords']:5.1f}%] {r['titulo']} ({rem})")
        print(f"    Track: {r['mejor_track']} | Hits: {kws}")
        print(f"    URL:   {r['url']}\n")


if __name__ == "__main__":
    main()
