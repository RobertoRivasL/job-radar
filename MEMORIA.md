# MEMORIA.md - Estado Operativo (Agente Trabajo)

**Última actualización:** 2026-12-25
**Directorio raíz:** `D:\proyectos\Trabajo`

## Entorno verificado
- ✅ Git: `2.50.1.windows.1`
- ✅ Node.js: `v22.17.0` / npm: `10.9.2`
- ✅ Python: `3.13.5`
- ✅ Entorno virtual `scrapers/.venv` con Scrapy `2.20.0` (`pip 26.3.1`) y proyecto `job_radar`.

## Estado de implementación
- ✅ Estructura de carpetas base en `D:\proyectos\Trabajo`.
- ✅ 6 PDFs limpios en `data/cvs_raw/`.
- 🟡 `data/cv_master.json` generado (pendiente validación de esquema).
- 🟡 `backend/config/matching_weights.json` creado.
- 🟡 `.agents/prompts/match_evaluator.md` v2 producción creado.
- 🟡 `backend/src/services/evaluate_offer.py` creado (pendiente ejecutar `pytest`).
- 🟡 `backend/tests/test_evaluate_offer.py` creado (pendiente ejecutar `pytest`).
- ⬜ Primer spider funcional en `scrapers/job_radar/spiders/`.

## Bloqueos / Deudas técnicas actuales
- Ningún spider ha sido probado contra un portal real (posibles protecciones anti-bot).
- Beneficios del GitHub Student Developer Pack quedan marcados como **por verificar vigencia** antes de integrarlos.

## Próximo paso exacto
1. Ejecutar `pytest backend/tests/test_evaluate_offer.py` para validar el evaluador determinista.
2. Crear el primer spider de prueba en `scrapers/job_radar/spiders/`.

