# Roadmap para subir el backend a 9/10

## Prioridad 1 - Seguridad y base profesional

- [x] Crear `.env.example` sin secretos.
- [ ] Rotar `SECRET_KEY`, password de DB y credenciales SMTP. Accion manual obligatoria antes de produccion.
- [x] Confirmar que `.env` no se suba al repo.
- [x] Configurar Alembic.
- [x] Crear migracion inicial del estado actual.
- [x] Convertir migraciones manuales recientes a migraciones Alembic.
- [x] Crear endpoint `/health`.
- [x] Hacer auditoria tolerante a fallos de DB.

## Prioridad 2 - Tests estables

- [x] Crear base de datos separada para tests.
- [x] Aislar tests con transacciones y rollback.
- [x] Evitar acumulacion de datos de prueba.
- [x] Medir cobertura con `pytest --cov`.
- [x] Agregar tests para organizaciones: get, update, duplicado y errores.
- [x] Agregar tests para OAuth: provider no soportado, state invalido, code invalido.
- [x] Agregar tests para auditoria y notificaciones.
- [x] Agregar tests adicionales para usuarios: duplicados, update, recovery y reset exitoso.
- [x] Agregar tests para membresias de organizacion: alta, duplicado, baja, listado y errores.
- [x] Agregar tests para configuracion de organizacion y politicas de sesion.

## Prioridad 3 - Autorizacion y auth avanzada

- [x] Agregar roles/permisos por modulo.
- [x] Agregar dependencias de autorizacion reusable.
- [x] Definir permisos por endpoint.
- [x] Restringir creacion/actualizacion de organizaciones a roles internos de Blackadia.
- [x] Mejorar OAuth con PKCE.
- [x] Validar perfiles OAuth con mas rigor.
- [x] Revisar politica de sesiones por organizacion.
- [x] Agregar limpieza de tokens expirados.

## Prioridad 4 - Calidad de codigo

- [x] Limpiar `flake8` global.
- [x] Corregir encoding roto.
- [x] Normalizar nombres y estilo.
- [x] Separar `auth/service.py` en servicios mas pequenos.
- [x] Evitar funciones largas.
- [x] Documentar flujos importantes.

## Prioridad 5 - Operacion

- [x] Docker Compose con backend + PostgreSQL.
- [x] Healthchecks de Docker.
- [x] CI con `pytest`, `flake8`, `bandit`.
- [x] Logs estructurados para produccion.
- [x] Rate limit con Redis para produccion.
- [x] Configuracion separada por ambiente.

## Orden recomendado para empezar

1. `.env.example` y rotacion de secretos.
2. Alembic y migraciones.
3. Base de datos de tests con rollback.
4. Limpieza `flake8` global.
5. Roles y permisos.
6. OAuth PKCE.
7. Auditoria y correos resilientes.
