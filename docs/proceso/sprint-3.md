# Sprint 3 · Integración y estándares

- **Fechas:** jueves 19 de noviembre – miércoles 2 de diciembre de 2026
- **Planificador:** [Sprint 3 en el GitHub Project](https://github.com/users/CodificandoAlonso/projects/3)
- **Objetivos específicos:** OE3 (segunda mitad: integración) y OE4 (estándares)

## Objetivo del sprint

Que los requisitos entren y salgan en formatos estándar y desde repositorios estándar, que el
sistema se use desde una CLI, una API y una web, que admita otros dominios sin código y que se
despliegue solo en una máquina limpia.

## Historias

| Historia | Título | Responsable | Estado |
|---|---|---|---|
| HU-11 | Modelo canónico y formatos de fichero estándar (Excel/CSV, ReqIF, SysML v2) | Arturo | Hecha |
| HU-12 | Leer requisitos de repositorios estándar (SysML v2 API, OSLC RM, biblioteca) | Arturo | Hecha |
| HU-13 | Línea de comandos y ejemplos en todos los formatos | Andrea | Hecha |
| HU-14 | Segundo dominio sobre el núcleo universal | Raúl | Hecha |
| HU-15 | Proponer el perfil de un dominio con el LLM | Raúl | Hecha |
| HU-16 | API REST y web de la demo | Andrea | Hecha |
| HU-17 | Despliegue en Docker, `make all` y entrega continua | Héctor | Hecha |
| HU-18 | Probar contra un repositorio SysML v2 real | Héctor | Hecha |

## Incremento

- Modelo canónico con los atributos de ISO/IEC/IEEE 29148 (ADR-008) y lectores/escritores de
  Excel/CSV con plantilla, ReqIF 1.2 y SysML v2 textual; una prueba comprueba que todos los
  formatos producen los mismos registros.
- Repositorios estándar (ADR-009): cliente de la SysML v2 API & Services, *Query Capability*
  OSLC RM 2.0 y biblioteca SQLite con líneas base; importación por URI con política de
  aprobación.
- CLI `reqexec` (`verify`, `convert`, `publish`, `library`, `template`…) y ejemplos generados en
  todos los formatos desde una única fuente.
- Segundo dominio (`hospital-logistics`) declarado solo con un perfil (ADR-010 y ADR-012).
- El LLM propone un borrador de perfil a partir de requisitos y documentos de empresa, que una
  persona revisa (ADR-011); demo 3 con el dominio de un almacén.
- API FastAPI con OpenAPI y web de la demo: proyectos, aprobación, veredictos, mapa de la
  evidencia y reproductor del plan (ADR-013).
- Imagen Docker, `make all` en una máquina limpia, CI con el job `all` y publicación de la
  imagen en GHCR; `release.yml` para las versiones.
- Repositorio SysML v2 de referencia (la *Pilot Implementation* de la OMG en Docker):
  `make demo-sysml` publica los requisitos en el servidor y los verifica leyéndolos de él.

## Sprint review (2 de diciembre)

Demostración en la web: importar los requisitos de la célula AMR desde Excel y desde ReqIF,
aprobar las IR, verificar y recorrer el plan en el mapa; cambiar al perfil del hospital;
proponer un perfil nuevo con el LLM a partir de documentos. Después, en consola,
`make demo-sysml`: los 8 requisitos vuelven del servidor SysML v2 sin pérdida y dan los
veredictos del oráculo. Pasan a *Hecho* RF-01, RF-08, RF-10, RF-11, RF-12, RF-14, RF-15, RF-16,
RF-17 y RNF-04. Queda terminado OE3.

## Retrospectiva

**Bien**

- El modelo canónico hizo que cada formato nuevo costara un lector y un escritor, sin tocar el
  núcleo.
- El segundo dominio salió sin código, solo con un perfil: confirma la decisión del dominio
  universal.

**A mejorar**

- El sprint se cargó al final: la web, el despliegue y el servidor SysML v2 se integraron en los
  tres últimos días.
- El servidor público de la SysML v2 API era demasiado lento (más de un minuto por página) y
  hubo que montar uno local en Docker.

**Acciones para el Sprint 4**

- Pruebas de integración de extremo a extremo antes de seguir añadiendo funciones.
- Cerrar lo que falta de OE4 (grafo RDF de trazabilidad con SHACL, RF-13) y evaluar la
  hipótesis (OE5) con el conjunto dorado.
- Documentación final, memoria y ensayo de la demo antes del 8 de diciembre.
