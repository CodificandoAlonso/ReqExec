# Guion de la defensa (PechaKucha: 20 diapositivas × 20 s)

Diapositivas: `presentacion/ReqExec.pdf` (`make slides`). Ábrelas a pantalla completa: cada
una pasa sola a los 20 s, así que caben unas 50 palabras por diapositiva. La demo va dentro
de las diapositivas, con capturas de la web real.

| # | Diapositiva | Qué se dice |
|---|---|---|
| 1 | Portada | Somos el equipo de ReqExec. Hemos construido una herramienta que comprueba si los requisitos de un sistema se cumplen, usando IA para entenderlos y un planificador automático para decidir. |
| 2 | Los requisitos se revisan tarde y a mano | Un requisito es una frase que dice qué debe hacer un sistema. Hoy se revisan a ojo, y muchos errores aparecen con el sistema ya montado. Corregirlos entonces puede costar hasta cien veces más que al escribirlos. |
| 3 | Preguntar a una IA tampoco basta | Probamos lo más fácil: preguntarle a Copilot si el robot cumple «no se entregan piezas sin inspeccionar». La respuesta correcta es que no. Acertó seis de diez veces, y con la misma pregunta cambiaba de opinión. |
| 4 | Necesidades del negocio | Quien escribe requisitos quiere saber al momento si se pueden cumplir. Calidad necesita una respuesta que se repita y una prueba revisable. Y la dirección quiere seguir con sus herramientas sin que nada dependa solo de la IA. |
| 5 | Nuestra propuesta | Repartimos el trabajo. La IA traduce la frase a una ficha con campos fijos, una persona la aprueba y un planificador decide si el sistema puede saltarse el requisito. Nuestra hipótesis es que así se acierta más y siempre igual. |
| 6 | Arquitectura | A la izquierda está la parte con IA, que puede variar. La aprobación humana es la frontera. A la derecha todo es cálculo: la ficha se traduce a PDDL, el planificador busca un plan y ese plan se valida antes de mostrarlo. |
| 7 | Solución tecnológica | Se usa desde una web, una API o la línea de comandos. La IA va por el SDK de GitHub Copilot, con la cuenta de Copilot o con clave propia. El núcleo es Python con Fast Downward, y todo se entrega en Docker. |
| 8 | Demo: el robot de la célula | El ejemplo: un robot recoge una pieza, la inspecciona y la entrega. Sale con un 70 % de batería y cada trayecto gasta un 10 %. Z1 es un atajo, pero tiene la puerta abierta y no puede entrar. |
| 9 | Demo: un resultado para cada requisito | Con un clic, los ocho requisitos reciben su resultado. Seis se cumplen y uno se incumple. «La interfaz debe ser intuitiva» queda como no formalizable, porque no hay forma objetiva de comprobarla. |
| 10 | Demo: cómo se incumple un requisito | El que se incumple es «no se entregan piezas sin inspeccionar». El planificador encuentra cómo: el robot pasa por QC, no inspecciona y deja la pieza en S2. La web reproduce ese recorrido paso a paso. |
| 11 | Demo: requisitos que chocan | Estos tres requisitos se cumplen por separado, pero no juntos: sin cargar, la batería baja al 40 % y el requisito pide más del 60 %. ReqExec señala exactamente cuáles chocan. |
| 12 | Demo: un requisito nuevo | Escribimos uno nuevo en español. La IA propone la ficha y espera. Cuando una persona la aprueba, se comprueba: el robot sí puede llegar a S2, así que el requisito se incumple, con su recorrido. |
| 13 | Demo: otro sistema, sin programar | Lo mismo funciona en un hospital. El sistema se describe en un fichero de texto, sin código, y para uno nuevo la IA puede proponer esa descripción a partir de los documentos de la empresa. |
| 14 | Encaja con las herramientas de la empresa | Los requisitos entran y salen en Excel, ReqIF para DOORS, SysML v2 y OSLC. Y cada resultado queda enlazado con su requisito en un grafo que se puede consultar. |
| 15 | ¿Acierta más que la IA sola? | Para comprobarlo preparamos 37 requisitos con la respuesta correcta decidida de antemano. ReqExec acierta todos y repite siempre la misma respuesta. Copilot solo, el 88 % y el 70 %. |
| 16 | Dónde se equivoca la IA sola | Copilot no ve nunca el choque entre los requisitos del hospital, y en ocho de diez intentos dice que no se puede entregar medicación sin escanear, cuando sí se puede. ReqExec acierta siempre. |
| 17 | Cómo lo hemos construido | Trabajamos con Scrum en GitHub: cuatro sprints y veintiséis historias. Cada cambio pasa por una pull request, 168 pruebas automáticas y un despliegue en una máquina limpia. El código QR lleva a la documentación. |
| 18 | Pregunta 1 | Los agentes harán buena parte del trabajo de cada fase, pero como propuesta. Su resultado varía con el modelo y el contexto, como hemos medido. Por eso van antes de una aprobación humana y de una comprobación determinista. |
| 19 | Pregunta 2 | Si programar ya no es lo caro, lo difícil es decidir qué construir y comprobar que sirve. Para eso sirve Scrum: backlog por valor, revisión con el usuario, retrospectiva y una definición de terminado clara. |
| 20 | Pregunta 3 | Tres elementos: una especificación revisada, ejecuciones reproducibles y una verificación independiente. Se miden con aciertos, repeticiones iguales, errores colados, tiempo y coste. En ReqExec: 100 %, diez de diez y cero errores. Gracias. |

## Si hay que enseñar la web en directo

1. `docker run --rm -p 8000:8000 -e REQEXEC_LLM_PROVIDER=copilot -e GH_TOKEN=<token> ghcr.io/codificandoalonso/reqexec:main`
   y abrir <http://localhost:8000/?presentacion>.
2. Demo 1 · Célula AMR → Abrir → Verificar todo → REQ-OP-004 → Comprobar consistencia.
3. Requisito nuevo: «El robot nunca debe llegar a la estación S2». Si la IA devuelve una
   ficha no válida (pasa a veces con los requisitos de seguridad), pulsa otra vez
   «Formalizar con IA».
