# Prueba Tecnica Full Stack - Entrega Implementada

Este repositorio contiene una implementacion funcional y su documentacion para la prueba tecnica:

1. Sistema de formularios de feedback flexible y multi idioma (FastAPI + Pydantic + datos mock).
2. Diseno de alto nivel para trazabilidad total de actividad en backend (FastAPI + MongoDB).

El objetivo de esta entrega es que puedas:

- Entender que se construye y por que.
- Defender decisiones de arquitectura y trade-offs en entrevista.
- Ejecutar y explicar el codigo con una guia clara.

## Estado actual

- API FastAPI implementada de punta a punta.
- Modelos Pydantic tipados y validados.
- Repositorios in-memory y SQLite (seleccionables por configuracion).
- Endpoints para backoffice y apps publicas.
- Pruebas de contrato incluidas.

## Indice de documentacion

- [Requisitos y Supuestos](docs/01-requisitos-y-supuestos.md)
- [Diseno de Dominio y Modelos](docs/02-diseno-del-dominio.md)
- [Contratos API FastAPI](docs/03-contratos-api.md)
- [Mock Data Layer y Flujo de Ejecucion](docs/04-mock-repository-y-flujo.md)
- [Plan de Implementacion (4-6h)](docs/05-plan-implementacion-4-6h.md)
- [Pregunta Abierta: Tracking de Actividad](docs/06-pregunta-abierta-tracking-backend.md)
- [Guion de Defensa Tecnica](docs/07-guion-defensa-tecnica.md)
- [Anexo: Ejemplo de Formulario Real](docs/08-anexo-ejemplo-formulario-real.md)

## Estructura del proyecto

```text
app/
	api/
		deps.py
		routers/
			backoffice.py
			public.py
	core/
		errors.py
	domain/
		enums.py
		models.py
		schemas.py
	repositories/
		interfaces.py
		in_memory.py
	services/
		forms.py
		submissions.py
	main.py
	seed.py
tests/
	test_api.py
```

## Ejecutar localmente

1. Crear entorno virtual.

```bash
python -m venv .venv
```

2. Instalar dependencias.

```bash
.venv/Scripts/python.exe -m pip install -r requirements.txt
```

3. Levantar API.

```bash
.venv/Scripts/python.exe -m uvicorn app.main:app --reload
```

4. Opcional: levantar API con SQLite.

```bash
set STORAGE_BACKEND=sqlite
set SQLITE_PATH=data/feedback.db
.venv/Scripts/python.exe -m uvicorn app.main:app --reload
```

5. Abrir documentacion interactiva.

- Swagger UI: http://127.0.0.1:8000/docs
- ReDoc: http://127.0.0.1:8000/redoc

## Ejecutar pruebas

```bash
.venv/Scripts/python.exe -m pytest -q
```

## Frontend

No hay frontend implementado en este repositorio.

Este proyecto entrega API y contratos de datos (como pedia la prueba). Para demo visual puedes usar Swagger en `/docs` o conectar luego un frontend separado (React, Vue o app mobile).

## Endpoints principales

Backoffice:

- `POST /v1/backoffice/forms`
- `GET /v1/backoffice/forms`
- `GET /v1/backoffice/forms/{form_id}/versions/{version}`
- `PUT /v1/backoffice/forms/{form_id}/versions/{version}`
- `POST /v1/backoffice/forms/{form_id}/versions`
- `POST /v1/backoffice/forms/{form_id}/versions/{version}/publish`
- `DELETE /v1/backoffice/forms/{form_id}/versions/{version}`
- `GET /v1/backoffice/forms/{form_id}/submissions`

Public:

- `GET /v1/public/forms/active`
- `POST /v1/public/forms/{form_id}/submissions`

Auxiliares:

- `GET /health`
- `GET /v1/public/form-types`

## Como usar este paquete para estudiar

1. Lee primero requisitos y supuestos.
2. Revisa el modelo de dominio para entender el nucleo de la solucion.
3. Practica los contratos API (que expones a backoffice vs apps).
4. Memoriza 3-4 decisiones clave y sus trade-offs (ver guion de defensa).
5. Usa tests y OpenAPI para preparar demo y defensa.

## Arquitectura implementada (resumen)

- `FormDefinition`: define un formulario versionado.
- `QuestionDefinition`: define preguntas reutilizables y traducibles.
- `FormSubmission`: captura respuestas de usuario con metadatos de canal/idioma.
- `InMemoryRepository`: simula persistencia para CRUD y consultas.

## Valor tecnico que muestra al cliente

- Diseno desacoplado entre definiciones de formulario y respuestas.
- Versionado para evolucion sin romper apps existentes.
- Contratos API claros por consumidor (backoffice/app).
- Validaciones Pydantic para calidad de datos.
- Estrategia de trazabilidad y auditoria para entorno real.

## Comandos utiles para demo en entrevista

1. Levantar API y abrir Swagger.
2. Publicar un formulario por endpoint backoffice.
3. Consultar formulario activo desde endpoint public.
4. Enviar submission valida.
5. Enviar submission invalida para mostrar validaciones.

Con esta base puedes explicar la solucion tecnica y defender trade-offs de arquitectura.
