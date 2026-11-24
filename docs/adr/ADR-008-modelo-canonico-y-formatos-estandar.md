# ADR-008: Modelo canónico ISO/IEC/IEEE 29148 y formatos estándar de entrada

- **Estado:** propuesta (noviembre de 2026)
- Requisitos: RF-11, RF-12, RF-14

## Contexto

Hasta ahora los requisitos entraban como un YAML propio `[{id, text}]`. En una empresa los
requisitos viven en herramientas de gestión (DOORS, Polarion, Jama, Codebeamer), en modelos
SysML v2 o, muy a menudo, en hojas de cálculo que se intercambian con clientes y proveedores.
Un formato propio obliga a transcribir a mano, pierde atributos (prioridad, estado, origen) y
rompe la trazabilidad con la herramienta de origen.

## Decisión

1. **Modelo canónico** (`src/reqexec/canonical.py`): un `RequirementRecord` con los atributos
   que ISO/IEC/IEEE 29148:2018 pide gestionar (identificación única, enunciado, tipo,
   prioridad, estado, método de verificación, justificación, origen, propietario y
   trazabilidad) más una parte formal opcional, que es la IR de ReqExec sin campos de ciclo de
   vida. Todo formato se traduce a este modelo (*canonical data model*): N lectores, no N×M
   conversores. Los atributos desconocidos se conservan (`attributes`) para no perder datos.
2. **Formatos soportados**, todos estándar:
   - **Excel (.xlsx, ECMA-376) y CSV (RFC 4180)** con plantilla, validación de listas y hoja
     de ayuda con el vocabulario del dominio. Es el formato «escalable» para personas.
   - **ReqIF 1.2 (OMG)**, el estándar de intercambio entre herramientas de requisitos. Nombres
     de atributo de la *ReqIF Implementation Guide* (`ReqIF.ForeignID`, `ReqIF.Text`,
     `ReqIF.Name`, `ReqIF.Category`) y espacios propios explícitos `ISO29148.*` y `ReqExec.*`.
     La salida valida contra el XSD oficial de la OMG.
   - **SysML v2 textual (OMG)**: `requirement` con *short name* (= `reqId`), `doc` y metadatos
     tipados `@ISO29148` y `@ReqExecIR` declarados en `ReqExecLibrary.sysml`. Cumple RF-11
     (exportación a SysML v2) y permite la importación.
3. **Notación compacta de condiciones** (`conditions.py`), común a todos los formatos, para que
   la parte formal quepa en una celda o en un atributo de texto:
   `part_location(p1) = s2; not inspected(p1)`, `battery >= 20`. Su formateo es canónico.
4. **Sin dependencias nuevas**: .xlsx con `zipfile` + `xml.etree`, ReqIF con `xml.etree`. Se
   cumple la regla del repositorio («sin dependencias sin acuerdo del equipo»).

## Alternativas descartadas

- *`openpyxl` / `reqif` (strictdoc) como dependencias*: más completos, pero añaden
  dependencias y su API cambia; el subconjunto que necesitamos es pequeño. Se usaron en
  desarrollo solo para **comprobar** que los ficheros generados se abren y validan.
- *Analizador completo de SysML v2*: la gramática KerML/SysML tiene cientos de producciones;
  se lee el subconjunto de requisitos y se recomienda validar con la *Pilot Implementation*.
- *JSON propio*: no lo abre ninguna herramienta de ingeniería.

## Consecuencias

- Los mismos 8 requisitos de la demo existen en 6 formatos y una prueba comprueba que todos
  producen **exactamente** los mismos registros (equivalencia entre formatos).
- Un requisito que llega formalizado desde la herramienta no pasa por el LLM.
- El lector SysML v2 no detecta errores semánticos del modelo (tipos, redefiniciones): esa
  validación queda fuera, en la herramienta MBSE.
