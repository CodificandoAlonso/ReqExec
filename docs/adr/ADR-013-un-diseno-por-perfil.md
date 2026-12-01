# ADR-013: Un diseño por perfil y una web organizada por proyectos

- **Estado:** aceptada (diciembre de 2026)
- Requisitos: RF-10, RF-16, RNF-02

## Contexto

ADR-010 preveía que cada perfil pudiera declarar varias versiones de diseño (`versions`, con
`access_control: enforced | not_enforced`). La célula AMR tendría dos: una que no aplica el
control de acceso, con un fallo puesto a propósito, y otra que lo aplica. Sería la misma
célula descrita dos veces, y en la web habría que reiniciar el servidor para enseñar la otra.

La revisión de la web para la demo encontró además que se podían mezclar un dominio y
requisitos de otro (verificarlos daba un error 500), que la navegación y las acciones estaban
mezcladas en la barra superior y que el informe no tenía vuelta.

## Decisión

- Un perfil describe un único diseño. La guarda de acceso se aplica siempre: una zona
  restringida con la guarda abierta no es accesible. No se implementan `versions`,
  `default_version` ni `access_control`, ni la versión en los resultados y en la biblioteca.
- Un fallo de la demo se muestra con un requisito que falla a propósito (REQ-OP-004: nada
  impide entregar la pieza sin inspeccionar) o con otro dominio, no con otra versión del mismo.
- La web se organiza por proyectos: un proyecto es un dominio con sus requisitos. Cambiar de
  dominio (`PUT /api/profile`) empieza con el espacio de trabajo vacío.

## Alternativas descartadas

- *Selector de versión en la web*: mantendría dos descripciones del mismo sistema y añadiría un
  concepto más que explicar en la demo.
- *Comparar versiones lado a lado*: obligaría a guardar resultados por versión.

## Consecuencias

- El oráculo tiene un único veredicto esperado por requisito, con la guarda de acceso aplicada.
  REQ-SAF-002 y HOS-003 se cumplen.
- Un perfil que declare `versions` se carga igual: esas claves se ignoran.
