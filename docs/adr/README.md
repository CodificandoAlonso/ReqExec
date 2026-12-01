# Decisiones de arquitectura (ADR)

Una decisión por fichero, con este formato: **Estado**, **Contexto**, **Decisión**,
**Consecuencias** y una línea `Requisitos: RF-xx, ...` que usa `make docs` para la matriz de
trazabilidad. Para añadir una, copia la más parecida y usa el siguiente número.

| ADR | Decisión |
|---|---|
| [001](ADR-001-llm-traduce-planificador-decide.md) | El LLM solo traduce a una IR; el veredicto lo decide un planificador |
| [002](ADR-002-pddl-y-unified-planning.md) | PDDL clásico sobre un dominio curado, con motores instalables por pip vía unified-planning |
| [003](ADR-003-copilot-sdk-byok-y-replay.md) | GitHub Copilot SDK con BYOK, y modo replay sin red |
| [004](ADR-004-aprobacion-humana-de-la-ir.md) | Ninguna IR se verifica sin aprobación humana |
| [005](ADR-005-monolito-python-fastapi.md) | Un único paquete Python con API FastAPI y web estática |
| [006](ADR-006-proceso-y-devops.md) | GitHub Flow, Scrum ligero y dos workflows de CI/CD |
| [007](ADR-007-simplificacion-del-plan-inicial.md) | Se abandona el plan de desarrollo con agentes autónomos |
| [008](ADR-008-modelo-canonico-y-formatos-estandar.md) | Modelo canónico ISO/IEC/IEEE 29148 y formatos estándar (Excel/CSV, ReqIF, SysML v2) |
| [009](ADR-009-repositorios-estandar-y-aprobacion.md) | Repositorios estándar (SysML v2 API, OSLC RM, biblioteca SQLite) y política de aprobación |
| [010](ADR-010-dominio-universal.md) | Dominio universal: núcleo ontológico + perfiles declarativos |
| [011](ADR-011-propuesta-de-perfil-por-llm.md) | El LLM propone un borrador de perfil; una persona lo revisa |
| [012](ADR-012-un-solo-dominio.md) | Un solo dominio: núcleo universal + perfiles |
| [013](ADR-013-un-diseno-por-perfil.md) | Un diseño por perfil y una web organizada por proyectos |
