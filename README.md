# ReqExec: requisitos ejecutables verificados por planificación

Proyecto 3 de *Digitalización de Ingeniería de Sistemas Complejos* (Máster en Ciencia y
Tecnología Informática, UC3M, 2026).

ReqExec convierte requisitos en lenguaje natural de un sistema ciberfísico en **veredictos
reproducibles con evidencia**. Un LLM (GitHub Copilot SDK) traduce cada requisito a una
representación intermedia (IR) tipada; una persona la aprueba; un núcleo determinista la
compila a PDDL y un planificador decide: **se cumple** (con un plan de ejemplo validado),
**se viola** (con un contraejemplo), **es imposible** o **no es formalizable**. Además detecta
conjuntos de requisitos incompatibles y señala el subconjunto mínimo en conflicto.

Caso demostrador: un robot móvil autónomo (AMR) que recoge una pieza, la inspecciona y la
entrega en una célula de fabricación (`domains/amr-cell/`).

## Equipo

| Rol | Persona |
|---|---|
| Product Owner | @Ragarr |
| Scrum Master / líder | @seniorbeto |
| Desarrollo | @CodificandoAlonso, @lopsal-1331, @Arturo-Hernanz-CM |
