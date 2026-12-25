# Configuración del proveedor LLM para Agente Trabajo

## Arquitectura y privacidad
`llm_extractor.py` usa un endpoint **OpenAI-compatible Chat Completions**, no la interfaz nativa de Gemini CLI. Un proveedor debe admitir `POST /chat/completions` con `messages` y devolver `choices[0].message.content` como texto JSON. Verifica la compatibilidad del proveedor y del modelo antes de usarlo.

La petición envía **título, descripción, país, ciudad y modalidad** de la oferta. No envía `cv_master.json` ni los PDF. No introduzcas datos personales en los avisos ni en los logs. Comprueba las condiciones de retención de datos del proveedor antes de usar un servicio externo.

## Variables de entorno (PowerShell, sesión actual)

```powershell
$env:AGENTE_LLM_URL = "https://TU-PROVEEDOR.example/v1/chat/completions"
$env:AGENTE_LLM_MODEL = "MODELO_COMPATIBLE"
$env:AGENTE_LLM_API_KEY = Read-Host "API key"
```

Sustituye la URL y el modelo por valores reales de tu proveedor. La URL de ejemplo no es un servicio funcional. Para servidores locales, se aceptan `http://localhost:PUERTO/...` o `http://127.0.0.1:PUERTO/...`.

No guardes claves en `GEMINI.md`, `MEMORIA.md`, Git, capturas ni scripts compartidos. Añade `.env`, `.env.*` (excepto `.env.example`), `data/cv_master.json`, `data/cvs_raw/` y `*.bak` al `.gitignore`.

## Ejecución

Desde `D:\proyectos\Trabajo`:

```powershell
python -m pytest backend/tests -v
python backend/src/services/location_evaluation_pipeline.py
```

Los archivos de salida se guardan en `data/`: `ofertas_evaluadas.json`, `ofertas_verificar.json`, `ofertas_descartar.json`, `informe_colas.csv`, `informe_colas.json`, `informe_colas.md`.

## Límites de la integración

1. La extracción automática identifica requisitos y comprueba citas literales contra la oferta.
2. `cv_evidence_verifier.py` localiza posibles coincidencias literales en el CV y guarda rutas JSON auditables. **No convierte esas coincidencias en cumplimiento automático.**
3. No se calculan porcentajes a partir de coincidencias de palabras. Para ejecutar `evaluate_offer.py` sigue siendo necesario un payload completo, validado y fundamentado.
4. Si el LLM falla, el JSON es inválido o falta evidencia, la oferta queda en la cola **verificar**.
5. El filtro geográfico debe recibir campos normalizados y confirmados; no se debe inferir elegibilidad remota solo por la palabra «remoto».

## Diagnóstico

- `Configura AGENTE_LLM_*`: faltan variables de entorno.
- `HTTP 401`: credencial inválida; `HTTP 429`: límite de peticiones.
- `JSONDecodeError`: el proveedor no devolvió JSON puro.
- `Evidencia no encontrada`: la cita no coincide literalmente con la descripción.
- Los informes contienen datos de ofertas: revísalos antes de compartirlos.
