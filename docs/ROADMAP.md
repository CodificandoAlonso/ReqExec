# Hoja de ruta

Lista corta de lo que queda, ordenada por valor para la demo y la nota. Antes de empezar una
tarea, escribe tu nombre al lado para no pisaros; al terminarla, bórrala de aquí y marca el
requisito como `Hecho` en `docs/requisitos.md`.

## Producto

- [ ] (descubrir que es) **RF-13 Grafo RDF de trazabilidad:** `src/reqexec/trace.py` con rdflib (OSLC RM/QM +
      PROV-O): requisito → IR → problema → veredicto → plan. Exportación Turtle.
- [ ] **Persistencia:** guardar y cargar el espacio de trabajo en un fichero JSON.
- [ ] **RNF-06 Rendimiento:** prueba que mida el tiempo de cada verificación.
- [ ] **Conectores contra servidores reales:** la SysML v2 API ya está probada contra la Pilot
      Implementation (`make demo-sysml`). Falta DOORS Next por OSLC (autenticación Jazz/OAuth)
      y validar los `.sysml` generados con el analizador de la Pilot Implementation.
- [ ] Mejorar la web
  - [ ] Explicacion en lenguaje natural de los resultados de la verificación (evidencias, conflictos, etc.)
  - [ ] Mejorar la explicabilidad de aprobación
- [ ] Generación de documentacion automatica, ver que se pide e implementar.

## Proceso y entrega
- [ ] Validar contra el enunciado que cumpimos todo
- [ ] Tema roles evaluacion 360, etc.
- [ ] Memoria final y presentación de la defensa (8 minutos). Material del estado del arte en
      `docs/archivo/plan-v3.md`, sección 2.
- [ ] Ensayar `make all` en una máquina limpia y crear la release `v1.0.0`.
