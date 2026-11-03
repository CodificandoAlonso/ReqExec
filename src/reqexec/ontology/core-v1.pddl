;; reqexec-core v1 — dominio PDDL NÚCLEO (universal), curado a mano.
;;
;; Es la «física» común a cualquier sistema de agentes que se desplazan, manipulan objetos,
;; aplican capacidades sobre ellos y consumen un recurso cuantizado. Cada dominio concreto
;; (perfil) solo aporta individuos, escenario y vocabulario; nunca PDDL nuevo.
;;
;; Alineamiento (ver core.yaml): agent ~ CORA:Robot (IEEE 1872-2015), location ~ región de
;; posición (IEEE 1872 POS), item ~ SUMO:Artifact, capability ~ capacidad/tarea
;; (IEEE 1872.2 AuR, IEEE 1872.1 RTR), level ~ nivel discretizado de un recurso (energía).
;;
;; Decisiones de modelado:
;;   - todos los predicados dinámicos llevan el agente (?a): admite varios agentes;
;;   - perform(?c) aplica cualquier capacidad sobre un objeto;
;;   - el control de acceso (enterable) está siempre en navigate: una zona restringida con la
;;     guarda abierta no es accesible;
;;   - las acciones prohibibles tienen un hecho habilitador explícito.

(define (domain reqexec-core)
  (:requirements :strips :typing)
  (:types agent location item capability level)
  (:predicates
    ;; posición y topología
    (at ?a - agent ?l - location)
    (connected ?from ?to - location)
    (enterable ?l - location)              ; derivado por el compilador (control de acceso)
    (restricted ?l - location)             ; hechos del escenario, para trazabilidad
    (guard-open ?l - location)
    ;; manipulación
    (item-at ?i - item ?l - location)
    (holding ?a - agent ?i - item)
    (free ?a - agent)
    ;; capacidades (procesos aplicados a objetos)
    (offers ?l - location ?c - capability)
    (done ?i - item ?c - capability)
    (not-done ?i - item ?c - capability)   ; complemento positivo (STRIPS sin negación)
    (enabled ?c - capability)              ; habilitador: prohibir perform(?c)
    ;; recurso cuantizado (energía)
    (resource-level ?a - agent ?b - level)
    (next ?lo ?hi - level)                 ; ?hi = ?lo + un escalón
    (allowed ?b - level)                   ; niveles permitidos por las invariantes
    (recharger ?l - location)
    (recharge-enabled))                    ; habilitador: prohibir recharge

  (:action navigate
    :parameters (?a - agent ?from ?to - location ?b ?b1 - level)
    :precondition (and (at ?a ?from) (connected ?from ?to) (enterable ?to)
                       (resource-level ?a ?b) (next ?b1 ?b) (allowed ?b1))
    :effect (and (not (at ?a ?from)) (at ?a ?to)
                 (not (resource-level ?a ?b)) (resource-level ?a ?b1)))

  (:action recharge
    :parameters (?a - agent ?l - location ?b ?b2 - level)
    :precondition (and (at ?a ?l) (recharger ?l) (recharge-enabled)
                       (resource-level ?a ?b) (next ?b ?b2) (allowed ?b2))
    :effect (and (not (resource-level ?a ?b)) (resource-level ?a ?b2)))

  (:action pick
    :parameters (?a - agent ?i - item ?l - location)
    :precondition (and (at ?a ?l) (item-at ?i ?l) (free ?a))
    :effect (and (not (item-at ?i ?l)) (holding ?a ?i) (not (free ?a))))

  (:action perform
    :parameters (?a - agent ?i - item ?l - location ?c - capability)
    :precondition (and (at ?a ?l) (offers ?l ?c) (holding ?a ?i) (enabled ?c))
    :effect (and (done ?i ?c) (not (not-done ?i ?c))))

  (:action place
    :parameters (?a - agent ?i - item ?l - location)
    :precondition (and (at ?a ?l) (holding ?a ?i))
    :effect (and (item-at ?i ?l) (not (holding ?a ?i)) (free ?a))))
