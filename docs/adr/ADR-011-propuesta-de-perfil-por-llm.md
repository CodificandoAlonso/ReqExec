# ADR-011: El LLM propone un borrador de perfil; una persona lo revisa

- **Estado:** aceptada (noviembre de 2026)
- Requisitos: RF-17, RF-16, RF-03

## Contexto

Con el dominio universal (ADR-010), un dominio nuevo ya no necesita PDDL ni código, pero
alguien tiene que escribir su `profile.yaml`: clases, individuos, alias de vocabulario,
escenario y versiones. Ese trabajo se hace leyendo la descripción del sistema, los documentos de
la empresa (normas, procedimientos) y los propios requisitos. Es la misma clase de traducción de
lenguaje natural a estructura que ya hace el formalizador con cada requisito.

## Decisión

1. Un paso 0 opcional en el pipeline (`src/reqexec/profiler.py`, `reqexec propose-profile`,
   `POST /api/profile-draft`). El LLM recibe el vocabulario del núcleo, un perfil completo de
   ejemplo (hospital), la descripción, los documentos y los requisitos, y devuelve un perfil en
   YAML.
2. El resultado es un **borrador**. Se valida contra el núcleo con el mismo código que carga
   cualquier perfil (`domain_from_profile`); si falla, el LLM recibe los errores y tiene un
   reintento. Nadie lo usa hasta que una persona lo revisa y lo acepta, con la misma regla que
   la IR de cada requisito (ADR-004).
3. Con `--base <perfil>` el LLM propone solo las adiciones, que se fusionan sin tocar lo que ya
   existía.
4. Documentos: .txt y .md directamente, .docx con la biblioteca estándar (`zipfile` y XML) y
   .pdf con **pypdf**, que es Python puro y no depende de nada del sistema (la alternativa,
   `pdftotext`, obligaba a instalar poppler en la imagen y en la CI).
5. No hay modo replay para esta propuesta. El YAML guardado ya es la grabación: con él y las IR
   grabadas (`REQEXEC_LLM_RECORD=1`) la demo 3 se puede repetir sin red.

## Consecuencias

- El núcleo determinista no cambia: el LLM sigue sin producir PDDL y sin llamarse desde el
  compilador, el planificador ni el verificador (regla 1).
- La demo 3 (`examples/warehouse/`) necesita un LLM real la primera vez. RNF-03 se cumple para
  las pruebas, la CI y las demos 1 y 2; las pruebas del paso 0 usan un LLM falso.
- Los documentos se truncan a 20 000 caracteres cada uno. Para documentos largos habría que
  resumir por trozos antes.
- El perfil propuesto solo puede usar lo que ofrece el núcleo. Si un documento describe algo que
  no cabe (p. ej. tiempos, varios recursos), el LLM lo omite o lo deja en la descripción; la
  revisión humana es la que lo detecta.
