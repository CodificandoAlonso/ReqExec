# ADR-009: Repositorios estándar de requisitos y política de aprobación al importar

- **Estado:** propuesta (noviembre de 2026)
- Requisitos: RF-15, RF-03

## Contexto

Además de ficheros, hay que cargar requisitos «desde una base de datos o biblioteca, a ser
posible estándar». En la industria hay dos estándares de acceso a repositorios relevantes:
la **SysML v2 API & Services** (OMG, para repositorios de modelos) y **OSLC RM** (OASIS, que
exponen DOORS Next y otras herramientas). Además hace falta un repositorio propio cuando no
hay herramienta corporativa, con control de configuración (revisiones y líneas base).

Por otra parte, la regla 2 del núcleo dice que nada se verifica sin aprobación humana. Al
importar de una herramienta donde el requisito ya está aprobado, ¿se vuelve a aprobar?

## Decisión

1. **SysML v2 API & Services** (`sources/sysml_api.py`): cliente REST con `urllib` que resuelve
   proyecto → rama (por defecto o con nombre) → *commit* → elementos, siguiendo la paginación
   por cabecera `Link`. Lee `RequirementUsage`/`RequirementDefinition`, `reqId`, `text` o
   `Documentation`, metadatos y requisitos anidados. También lee un volcado JSON (sin red).
2. **OSLC RM 2.0** (`sources/oslc.py`): *Query Capability* con `oslc.where`, paginación por
   `oslc:nextPage`, RDF/XML con `xml.etree`; `dcterms:*` y `oslc_rm:decomposes` (padre).
   Atributos propios en el espacio `rx:` (forma OSLC de extender recursos).
3. **Biblioteca local** (`src/reqexec/sources/library.py`, `src/reqexec/data/sql/library.sql`): SQLite (en la
   biblioteca estándar de Python) con SQL portable a PostgreSQL: revisiones inmutables por hash
   de contenido (importaciones idempotentes), líneas base inmutables, enlaces de trazabilidad y
   **evidencias** de verificación ligadas a revisión y versión del dominio.
4. **Selección por URI** (`sources/__init__.py`): `sysmlv2+https://…?project=`,
   `oslc+https://…`, `sqlite:///…?baseline=`, ficheros por extensión, y *plugins* por
   *entry point* `reqexec.sources` para conectores corporativos sin tocar el código.
5. **Política de aprobación explícita** (`bridge.py`): `never` (por defecto en la API),
   `source` (por defecto en la CLI: se aprueban solo los que están `APPROVED`/`BASELINED` en
   el origen **y** traen la parte formal revisada allí) y `all` (solo demos). Lo formalizado
   por el LLM durante la importación nunca se aprueba solo.
6. **Seguridad**: la importación por URI desde la API está desactivada salvo
   `REQEXEC_ALLOW_URI_IMPORT=1` (riesgo SSRF y lectura de ficheros del servidor). Las
   credenciales van en variables de entorno (`REQEXEC_SYSML_API_TOKEN`, `REQEXEC_OSLC_*`).

## Alternativas descartadas

- *SQLAlchemy / PostgreSQL desde el principio*: más dependencias y un servicio más en
  `make all`. La interfaz `RequirementSource` permite sustituir la biblioteca sin cambios.
- *`rdflib` para OSLC*: se añadirá con RF-13 (grafo RDF); el lector actual no cambia de
  interfaz.
- *Reaprobar siempre en ReqExec*: duplica el trabajo de revisión ya hecho en la herramienta
  corporativa y desincroniza ambos sistemas.

## Consecuencias

- Los conectores de red solo se han probado contra servidores simulados (dobles de prueba)
  y un volcado **sintético**; antes de producción hay que probarlos contra la herramienta real
  (autenticación Jazz/OAuth de DOORS Next, por ejemplo, queda fuera).
- La biblioteca permite verificar «la línea base B1 con el dominio v2» y conservar la
  evidencia, que es lo que pide una auditoría de V&V.
