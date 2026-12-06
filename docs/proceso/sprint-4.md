# Sprint 4 · Pruebas, calidad y cierre

- **Fechas:** jueves 3 – domingo 6 de diciembre de 2026
- **Planificador:** [Sprint 4 en el GitHub Project](https://github.com/users/CodificandoAlonso/projects/3)
- **Objetivos específicos:** OE4 (trazabilidad) y OE5 (evaluación de la hipótesis)

## Objetivo del sprint

Demostrar con datos que el sistema cumple la hipótesis, cerrar la trazabilidad con un grafo RDF
validado, publicar la documentación y dejar preparada la entrega: memoria, guion de la demo y
versión `v1.0.0`.

## Historias

| Historia | Título | Responsable | Estado |
|---|---|---|---|
| HU-19 | Pruebas de integración de extremo a extremo | Héctor | Hecha |
| HU-20 | Documentación del repositorio | Alberto | Hecha |
| HU-21 | Grafo RDF de trazabilidad validado con SHACL | Arturo | Hecha |
| HU-22 | Evaluar la hipótesis con el conjunto dorado | Raúl | Hecha |
| HU-23 | Medir el tiempo de verificación por requisito | Héctor | Hecha |
| HU-24 | Publicar la documentación en GitHub Pages | Alberto | Hecha |
| HU-25 | Memoria final y guion de la demo | Alberto | Hecha |
| HU-26 | Release v1.0.0 | Héctor | Hecha |

## Incremento

- Pruebas de integración de extremo a extremo: importación con política de aprobación,
  verificación y exportación por la CLI y por la API REST.
- Conjunto dorado de 37 casos (12 con fallo o conflicto introducido, 6 no formalizables) con el
  veredicto fijado antes de evaluar, y `make eval`, que mide P1–P4 de ReqExec frente a un LLM
  juez (GitHub Copilot) cuyas respuestas quedan grabadas para repetir la medición sin red.
- Prueba de rendimiento: cada requisito de la demo se verifica en menos de 10 s.
- Grafo RDF de trazabilidad (OSLC RM/QM y PROV-O) validado con SHACL y consultado con SPARQL;
  `reqexec verify --trace` lo exporta en Turtle.
- Web de la documentación con MkDocs Material, publicada en GitHub Pages desde la CI, con una
  portada que explica cómo desplegar la aplicación en dos minutos; el planteamiento, completo,
  con el estado de la cuestión y referencias comprobadas.
- Presentación de la defensa en LaTeX (plantilla UC3M) y guion de la demo de 8 minutos.
- Integración por *pull request* (#1–#6), cada una con `make check` y `make all` en verde.
- Versión `v1.0.0`: imagen en GHCR y paquete del repositorio en la *release*.

## Sprint review (6 de diciembre)

Se ejecutó `make eval` sobre el conjunto dorado. ReqExec acierta el 100 % de los veredictos con
resultados idénticos en las 10 ejecuciones; el LLM juez se queda en el 88 % de aciertos, el 70 %
de reproducibilidad y el 74 % de sensibilidad, y no detecta en ninguna ejecución el conflicto
entre los requisitos del hospital. La hipótesis queda corroborada. Después se revisó la web de la
documentación publicada y se formalizó y verificó con Copilot un requisito nuevo, el mismo que
recoge el guion de la demo. Pasan a *Hecho* RF-13 y RNF-06: los 23
requisitos del sistema están hechos y cada uno tiene su prueba. Queda terminado OE5.

## Retrospectiva

**Bien**

- Fijar el veredicto esperado antes de escribir el evaluador (primer commit de HU-22) da a la
  evaluación una base que se puede auditar en el historial.
- El núcleo determinista y los perfiles declarativos permitieron ampliar el conjunto dorado sin
  tocar código del verificador.
- Integrar por *pull request* hizo visible cada cambio con su CI y su historia del planificador.

**A mejorar**

- Mantener el planteamiento al día en cada sprint en lugar de completarlo al final.
- Repartir desde el principio los permisos de administración del repositorio, que hacen falta
  para ajustes como GitHub Pages.

**Acciones para la entrega**

- Ensayar la defensa con el guion de `presentacion/guion-demo.md`.
- Evaluación 360º del equipo y del líder.
- Generar el paquete para Aula Global con `make package GRUPO=<nombre>`.
