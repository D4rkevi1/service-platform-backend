# Modulo AI Recognition

## Objetivo

Centralizar en `plataforma-servicios` las solicitudes de reconocimiento inteligente de SigthSocial.

El frontend no debe consumir Gemini ni otro proveedor IA directamente. Debe enviar la captura al backend, y el backend decide proveedor, modelo, limites, fallback y auditoria.

## Ruta

```http
POST /api/v1/ai/recognize
Authorization: Bearer <access_token>
Content-Type: application/json
```

## Request

```json
{
  "mode": "environment",
  "photo_source": "data:image/jpeg;base64,...",
  "language_code": "es-CO"
}
```

## Modes

```text
environment
people
objects
```

## Response

```json
{
  "mode": "environment",
  "provider": "plataforma-servicios",
  "model": "fallback-local",
  "status": "ok",
  "result_text": "Modo demo activo...",
  "items": ["imagen_recibida", "entorno_pendiente_ia"],
  "fallback": true,
  "error": null
}
```

## Archivos

```text
app/modules/ai_recognition/routes.py
app/modules/ai_recognition/schema.py
app/modules/ai_recognition/service.py
```

## Estado Actual

El modulo puede consumir Gemini desde backend si se configura:

```env
AI_PROVIDER=gemini
AI_MODEL=gemini-2.5-flash-lite
GOOGLE_GENAI_API_KEY=<secret>
AI_FALLBACK_ENABLED=true
AI_GEMINI_OBJECTS_ENABLED=false
AI_MAX_OUTPUT_TOKENS=250
```

Tambien se puede volver a `gemini-2.0-flash-lite` si el proyecto/API key no tiene acceso a `2.5`.

Si Gemini falla por cuota, modelo no disponible, API key invalida o error de red, el backend responde fallback local sin tumbar el frontend.

Politica de costo actual:

- `environment`: puede usar Gemini Lite.
- `people`: puede usar Gemini Lite.
- `objects`: no usa Gemini por defecto. Responde fallback/local para evitar gasto en detecciones simples.
- Salida limitada a `AI_MAX_OUTPUT_TOKENS=250`.

## Auditoria

Cada reconocimiento registra trazabilidad con:

```text
modulo=ai
tabla=ai_recognition
accion=RECOGNIZE_<MODE>
usuario_id=<usuario autenticado>
provider=plataforma-servicios
model=fallback-local
fallback=true
photo_source_size=<tamano>
```

No se registra la imagen completa en logs.

## Evolucion Recomendada

Crear adaptadores de proveedor:

```text
app/modules/ai_recognition/providers/
  base.py
  fallback.py
  gemini.py
```

Agregar configuracion:

```env
AI_PROVIDER=gemini
AI_MODEL=gemini-2.5-flash-lite
AI_MAX_REQUESTS_PER_USER_DAY=20
AI_MAX_IMAGES_PER_USER_DAY=10
AI_FALLBACK_ENABLED=true
AI_GEMINI_OBJECTS_ENABLED=false
AI_MAX_OUTPUT_TOKENS=250
```

Agregar tabla de consumo:

```text
ai_usage
  id
  usuario_id
  provider
  model
  mode
  input_size
  input_tokens
  output_tokens
  estimated_cost
  status
  error
  created_at
```

Agregar tabla de historial:

```text
ai_recognitions
  id
  usuario_id
  mode
  result_text
  items_json
  fallback
  provider
  model
  created_at
```

## Reglas de Costo

Recomendado:

```text
MAX_REQUESTS_PER_USER_PER_DAY = 20
MAX_IMAGES_PER_USER_PER_DAY = 10
CACHE_RESPONSES = true
FALLBACK_MODE = true
```

Estrategia:

```text
fallback local
  -> modelo barato
  -> modelo fuerte solo si es necesario
```
