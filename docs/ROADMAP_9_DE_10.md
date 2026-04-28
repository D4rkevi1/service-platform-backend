# Roadmap para subir el backend a 9/10

## Prioridad 1 - Seguridad y base profesional

- [x] Crear `.env.example` sin secretos.
- [ ] Rotar `SECRET_KEY`, password de DB y credenciales SMTP.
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

## Prioridad 3 - Autorizacion y auth avanzada

- [x] Agregar roles/permisos por modulo.
- [x] Agregar dependencias de autorizacion reusable.
- [x] Definir permisos por endpoint.
- [x] Mejorar OAuth con PKCE.
- [x] Validar perfiles OAuth con mas rigor.
- [ ] Revisar politica de sesiones por organizacion.
- [x] Agregar limpieza de tokens expirados.

## Prioridad 4 - Calidad de codigo

- [x] Limpiar `flake8` global.
- [ ] Corregir encoding roto.
- [ ] Normalizar nombres y estilo.
- [ ] Separar `auth/service.py` en servicios mas pequenos.
- [ ] Evitar funciones largas.
- [ ] Documentar flujos importantes.

## Prioridad 5 - Operacion

- [x] Docker Compose con backend + PostgreSQL.
- [x] Healthchecks de Docker.
- [x] CI con `pytest`, `flake8`, `bandit`.
- [ ] Logs estructurados para produccion.
- [ ] Rate limit con Redis para produccion.
- [x] Configuracion separada por ambiente.

## Orden recomendado para empezar

1. `.env.example` y rotacion de secretos.
2. Alembic y migraciones.
3. Base de datos de tests con rollback.
4. Limpieza `flake8` global.
5. Roles y permisos.
6. OAuth PKCE.
7. Auditoria y correos resilientes.
