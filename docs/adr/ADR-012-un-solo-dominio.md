# ADR-012: Un solo dominio: núcleo universal + perfiles

- **Estado:** aceptada (diciembre de 2026); el fallo de diseño como versión del perfil, sustituido por ADR-013
- Requisitos: RF-04, RF-16, RNF-02

## Contexto

Con ADR-010 se planteó conservar, junto al perfil `domains/amr-cell/profile.yaml` sobre el
núcleo universal, un dominio curado propio de la célula AMR (su YAML, sus PDDL y su
compilador) como referencia para la demo. Al integrar la API y la web vimos que mantener los
dos duplicaría el verificador, el espacio de trabajo, el mapa de la web y las ramas de la API
y la CLI, y obligaría a explicar dos sistemas en la demo, sin dar veredictos distintos.

## Decisión

Solo queda el dominio universal. `Workspace` trabaja siempre sobre un perfil (`amr-cell` por
defecto) y `Verifier` construye el problema con `UniversalDomain.build_problem`. Cambiar de
perfil crea un espacio de trabajo nuevo, con un formalizador para el vocabulario de ese perfil.

El PDDL sigue siendo curado (ADR-002): es el núcleo `core-v1.pddl`, revisado por personas y
compartido por todos los perfiles. El fallo de diseño de la demo es la versión v1 del perfil
(`access_control: not_enforced`).

## Alternativas descartadas

- *Mantener los dos caminos*: el doble mantenimiento no aporta veredictos distintos.
- *Dejar el dominio curado y retirar los perfiles*: perdería el segundo dominio y la propuesta
  de perfil por LLM (ADR-011).

## Consecuencias

- El oráculo `examples/amr-cell/requirements.yaml` se comprueba con el perfil
  (`tests/test_examples.py`).
- Los planes se muestran en el vocabulario del perfil (`move`), traducidos desde las acciones
  del núcleo (`navigate`).
- Un dominio que no quepa en el núcleo exige ampliar el núcleo (otra versión de
  `core-v1.pddl`), no escribir un PDDL propio.
