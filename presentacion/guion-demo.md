# Guion de la defensa (8 minutos)

Diapositivas: `presentacion/ReqExec.pdf` (`make slides`). Demo en la web, en
<http://localhost:8000/?presentacion> (modo presentación: letra grande).

## Antes de empezar

1. Arrancar la app con la clave de IA:
   `docker run --rm -p 8000:8000 -e REQEXEC_LLM_PROVIDER=copilot -e GH_TOKEN=<token> ghcr.io/codificandoalonso/reqexec:main`
2. Abrir la web y comprobar que arriba a la derecha pone «IA: copilot».
3. Plan B sin red: el mismo `docker run` sin las variables (respuestas grabadas); se salta el
   paso del requisito nuevo.

## Minuto a minuto

| Tiempo | Qué se enseña | Qué se dice |
|---|---|---|
| 0:00–1:15 | Diapositivas «El problema» e «Hipótesis» | Los requisitos se comprueban tarde y a mano; un LLM solo no es fiable ni reproducible. Nuestra hipótesis: LLM para traducir, persona para aprobar, planificador para decidir. |
| 1:15–2:15 | «Del texto al veredicto» y «Patrones y veredictos» | La frontera: el LLM solo propone la IR; desde la aprobación todo es determinista y cada veredicto trae su evidencia. |
| 2:15–3:15 | **Web:** Inicio → Demo 1 · Célula AMR → Abrir → Verificar todo | Ocho requisitos de un robot; cada uno con su veredicto. |
| 3:15–4:15 | **Web:** REQ-OP-004 → ▶ | «No se entregan piezas sin inspeccionar»: el planificador encuentra un contraejemplo y lo reproducimos en el mapa paso a paso. |
| 4:15–5:00 | **Web:** Comprobar consistencia | Tres requisitos que por separado se cumplen son incompatibles: el sistema señala exactamente cuáles. |
| 5:00–6:00 | **Web:** Nuevo requisito: «El robot nunca debe llevar la pieza a la zona Z1» → revisar la IR → Aprobar → Verificar | La IA lo formaliza como requisito de seguridad, una persona lo aprueba y el planificador demuestra que se cumple: la puerta abierta impide entrar en Z1. |
| 6:00–7:00 | «Evaluación de la hipótesis» y «Dónde se equivoca el LLM solo» | 37 casos: ReqExec 100 % y 10/10 ejecuciones idénticas; el LLM solo 88 % y 70 %, y no ve nunca el conflicto del hospital. |
| 7:00–8:00 | «Conclusiones» y «Pruébalo» | Estándares, un solo comando, Scrum en GitHub; la web de la documentación explica cómo desplegarlo en 2 minutos. |

