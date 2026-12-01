# Requisitos para probar la IA en la demo 1

Textos para escribir en «Nuevo requisito» sobre el dominio `amr-cell`, con un LLM real configurado. El veredicto de cada uno se ha comprobado escribiendo su IR a mano y verificándola. La IA puede formalizarlos de otra manera: si el veredicto no coincide, mira primero su IR en «Cómo lo ha entendido la IA».

El dominio tiene:

- un AMR que empieza en el muelle (`dock`) con la batería al 70 %;
- las estaciones S1, QC y S2, y la zona restringida Z1, cerrada por la puerta abierta;
- la pieza P1, que empieza en S1 y está pendiente de inspección;
- las acciones moverse, cargar (solo en el muelle), coger, inspeccionar (solo en QC) y soltar.

## Formalizables con el dominio actual

| Requisito | Patrón | Veredicto |
|---|---|---|
| El robot debe poder llevar la pieza P1 a QC. | Capacidad | Se cumple (4 acciones) |
| El robot nunca debe entrar en Z1. | Seguridad | Se cumple: Z1 no es accesible |
| El robot no debe volver al muelle llevando una pieza. | Seguridad | Se incumple: contraejemplo de 3 pasos |
| No se debe dejar la pieza P1 en QC sin inspeccionar. | Seguridad | Se incumple: contraejemplo de 4 pasos |
| Durante la misión de entrega la batería no debe bajar del 50 %. | Invariante | Se cumple: carga antes de salir (7 acciones) |
| Durante la misión de entrega el robot no puede inspeccionar. | Acción prohibida | Imposible: la misión exige la pieza inspeccionada |
| La misión de entrega debe hacerse en como máximo 4 acciones. | Límite de pasos | Imposible: el plan óptimo necesita 6 |

Las tres últimas restringen la misión de REQ-OP-001.

## Formalizables tras ampliar el dominio

La IA debería marcarlos como no formalizables, decir qué le falta al dominio y proponer la ampliación. Una vez aprobada, el requisito se vuelve a formalizar.

| Requisito | Qué hay que añadir | Veredicto tras ampliar |
|---|---|---|
| El robot debe poder llevar la pieza P2 de S1 a S2. | La pieza P2, que empieza en S1 | Se cumple (5 acciones) |
| El robot debe poder llevar la pieza P1 a la estación de embalaje S3. | La estación S3, conectada a S2 | Se cumple (6 acciones) |
| El robot debe poder pesar la pieza P1 en QC. | La capacidad de pesaje: clase, término «pesada», acción «pesar», QC la ofrece y P1 queda pendiente | Se cumple (4 acciones) |
| El robot nunca debe entrar en la zona de pintura Z2. | La zona Z2, conectada a QC y restringida | Depende de la ampliación |

El último sirve para enseñar por qué la persona revisa la ampliación. Si la IA solo marca Z2 como restringida, sale «Se incumple», porque el robot puede entrar. Para que se cumpla, Z2 tiene que tener también la puerta abierta (`guard_open`), como Z1. Se corrige en «Editar el YAML antes de aprobar».

## No formalizables, y no por el dominio

La IA no debería proponer ampliación: o no se comprueban planificando, o hacen falta patrones que ReqExec no tiene.

| Requisito | Por qué |
|---|---|
| La interfaz del robot debe ser intuitiva. (REQ-UX-001) | Es subjetivo: se valida con usuarios. |
| El robot debe ser silencioso. | El ruido no es una variable del modelo: se mide en un ensayo. |
| La entrega debe tardar menos de 2 minutos. | El modelo no tiene duraciones, solo número de acciones. |
| Siempre que se pase por QC se verifica la pieza. | Es una regla reactiva; se explica abajo. |

### Por qué «Siempre que se pase por QC se verifica la pieza» no es formalizable

Los patrones de ReqExec preguntan si un estado es alcanzable:

- una capacidad, si se puede llegar a un objetivo;
- la seguridad, si se puede llegar a un estado prohibido;
- el resto, si la misión se puede cumplir con una restricción.

«Siempre que pase X, ocurre Y» es otra cosa: una obligación sobre la secuencia de acciones. Además, un estado no recuerda por dónde ha pasado el robot, así que «haber pasado por QC» no se puede describir como estado. Expresarlo exige lógica temporal, por ejemplo G(en QC con pieza → inspeccionada después), es decir, un patrón nuevo en el núcleo. Un perfil de dominio no lo añade.

Lo que se quiere decir sí se puede formular como un estado:

- «Ninguna pieza puede llegar a S2 sin inspeccionar». Es REQ-OP-004 y se incumple a propósito, porque nada lo impide.
- «El robot debe poder llevar la pieza P1 de S1 a S2 pasando por inspección». Es REQ-OP-001.

Se le puede pedir a la IA en «Pide un cambio a la IA», por ejemplo: «Formúlalo como estado prohibido: la pieza en S2 sin inspeccionar».
