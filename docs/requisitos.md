# Requisitos del sistema ReqExec

Requisitos del propio sistema (no confundir con los requisitos del robot de la demo, que
están en `examples/amr-cell/requirements.yaml` y usan ids `REQ-...`).

- **Verificación**: cómo se comprueba. Si empieza por "CI", lo comprueba el pipeline en vez de
  una prueba concreta.
- **Estado**: `Hecho` o `Pendiente`. Cada requisito `Hecho` debe tener al menos una prueba con
  `@pytest.mark.req("<id>")`; `make docs` falla si no la tiene.

La matriz Requisitos ↔ ADR ↔ Componentes ↔ Pruebas se genera con `make docs` en
`build/docs/trazabilidad.md`.

## Funcionales

| Id | Requisito | Verificación | Estado |
|---|---|---|---|
| RF-01 | El sistema importa requisitos en lenguaje natural desde un fichero YAML o desde la web, con un identificador único por requisito. | Prueba funcional con los ejemplos | Hecho |
| RF-02 | Un formalizador basado en IA generativa traduce cada requisito a una IR tipada (patrón, condiciones, EARS e interpretación) que se valida contra el modelo de datos. La persona puede pedirle retoques en lenguaje natural. | Pruebas unitarias del formalizador | Hecho |
| RF-03 | La IR solo puede usar el vocabulario del dominio y ningún requisito se verifica sin aprobación humana de su IR. | Pruebas unitarias y de API | Hecho |
| RF-04 | El sistema compila la IR a un problema PDDL de forma determinista sobre el núcleo curado y el perfil del dominio. | Pruebas del dominio universal (determinismo del problema) | Hecho |
| RF-05 | El sistema emite un veredicto (SATISFIED, VIOLATED, UNREACHABLE, UNKNOWN, NOT_FORMALIZABLE) para cada requisito según su patrón. | Pruebas funcionales por patrón | Hecho |
| RF-06 | Todo plan o contraejemplo se valida antes de mostrarse como evidencia. | Pruebas funcionales | Hecho |
| RF-07 | Si un conjunto de requisitos es inconsistente, el sistema devuelve un subconjunto mínimo en conflicto. | Caso REQ-OP-001/005/006 | Hecho |
| RF-08 | El usuario puede editar, aprobar, retirar la aprobación y eliminar requisitos. | Prueba de API | Hecho |
| RF-09 | El sistema genera un informe HTML con texto, IR, veredicto, evidencia y problema PDDL de cada requisito. | Prueba de CLI y de API | Hecho |
| RF-10 | El sistema expone sus funciones en una API REST descrita en OpenAPI y en una web para la demo. | Prueba de API | Hecho |
| RF-11 | El sistema exporta cada requisito aprobado como elemento SysML v2 textual. | Prueba unitaria | Hecho |
| RF-12 | El sistema importa y exporta requisitos en ReqIF. | Prueba funcional | Hecho |
| RF-13 | El sistema registra requisitos, IR, veredictos y evidencias en un grafo RDF (OSLC RM/QM). | Prueba unitaria (SHACL sin violaciones y consulta SPARQL de la cadena) | Hecho |
| RF-14 | El sistema importa y exporta requisitos en formatos estándar (Excel/CSV con plantilla, ReqIF, SysML v2) a través de un modelo canónico con los atributos de ISO/IEC/IEEE 29148, sin pérdida de atributos. | Pruebas de equivalencia entre formatos | Hecho |
| RF-15 | El sistema carga requisitos desde repositorios estándar (SysML v2 API & Services, OSLC RM 2.0) y desde una biblioteca local versionada con líneas base y evidencias. | Pruebas con servidores simulados y biblioteca; prueba contra la Pilot Implementation de la OMG (`make demo-sysml`) | Hecho |
| RF-16 | Los dominios se definen como perfiles declarativos de un núcleo ontológico universal (alineado con IEEE 1872), sin PDDL ni código por dominio. | Oráculo de la demo con el perfil amr-cell y segundo dominio | Hecho |
| RF-17 | Un LLM propone un borrador de perfil de dominio a partir de los requisitos (cualquier formato estándar), una descripción del sistema y documentos de empresa (.pdf, .docx, .txt, .md), o solo las adiciones a un perfil existente. Si un requisito no es formalizable porque al dominio le falta algo, se propone ampliar el perfil actual y, al aprobarlo, el requisito se vuelve a formalizar sin perder el proyecto. El borrador se valida contra el núcleo y una persona lo revisa antes de usarlo. | Pruebas con un LLM falso y demo 3 con un LLM real | Hecho |

## No funcionales

| Id | Requisito | Verificación | Estado |
|---|---|---|---|
| RNF-01 | El proveedor y el modelo de LLM se configuran con variables de entorno, sin tocar código (GitHub Copilot SDK, con BYOK). | Prueba unitaria de configuración | Hecho |
| RNF-02 | Con la misma IR aprobada y el mismo perfil del dominio, el veredicto y el plan son idénticos en ejecuciones repetidas. | Prueba de reproducibilidad | Hecho |
| RNF-03 | Todo el sistema (pruebas, CI y demo) funciona sin red con respuestas grabadas del LLM (modo replay). | Pruebas del modo replay | Hecho |
| RNF-04 | `make all` construye, prueba, documenta, despliega y arranca el sistema en una máquina limpia con Docker, make, git y uv. | CI: job `all` | Hecho |
| RNF-05 | La cobertura de líneas es de al menos el 80 % y el código pasa ruff y mypy sin errores. | CI: job `check` | Hecho |
| RNF-06 | La verificación de cada requisito de la demo tarda menos de 10 s. | Prueba de rendimiento | Hecho |
