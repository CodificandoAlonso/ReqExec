// Generado por reqexec. SysML v2 (OMG), notación textual.
// Metadatos tipados en ReqExecLibrary.sysml (data/sysml/).
package AmrCellRequirements {
    private import ReqExecLibrary::*;

    requirement <'REQ-OP-001'> REQ_OP_001 {
        doc /* El robot tiene que poder llevar la pieza P1 de S1 a S2 pasando por inspección. */
        @ISO29148 {
            title = "Misión de entrega";
            reqType = "FUNCTIONAL";
            priority = "CRITICAL";
            status = "APPROVED";
            verificationMethod = "ANALYSIS";
            source = "Jefe de célula";
            owner = "equipo-reqexec";
        }
        @ReqExecIR {
            pattern = "CAPABILITY";
            ears = "The system shall be able to deliver part P1 to S2 after inspecting it at QC.";
            goal = "part_location(p1) = s2; inspected(p1)";
            interpretation = "La misión requiere que P1 termine en S2 y esté inspeccionada; el paso por QC queda expresado mediante la condición inspected(P1)=true.";
        }
    }

    requirement <'REQ-OP-003'> REQ_OP_003 {
        doc /* Durante la misión la batería no debe bajar del 20 %. */
        @ISO29148 {
            title = "Batería mínima 20 %";
            reqType = "OPERATIONAL";
            priority = "HIGH";
            status = "APPROVED";
            verificationMethod = "ANALYSIS";
            owner = "equipo-reqexec";
            parent = "REQ-OP-001";
        }
        @ReqExecIR {
            pattern = "STATE_INVARIANT";
            ears = "While mission REQ-OP-001 is active, the battery shall remain greater than or equal to 20%.";
            mission = "REQ-OP-001";
            invariant = "battery >= 20";
            interpretation = "La batería debe mantenerse durante toda la misión en un nivel mínimo de 20 %, representado por el valor entero 20.";
        }
    }

    requirement <'REQ-SAF-002'> REQ_SAF_002 {
        doc /* Nunca debe entrar en una zona restringida con la puerta abierta. */
        @ISO29148 {
            title = "Zona restringida";
            reqType = "SAFETY";
            priority = "CRITICAL";
            status = "APPROVED";
            verificationMethod = "ANALYSIS";
            source = "ISO 3691-4";
            owner = "equipo-reqexec";
        }
        @ReqExecIR {
            pattern = "SAFETY";
            ears = "If a restricted zone has its door open, then the AMR shall not enter that zone.";
            forbidden = "position = z1";
            interpretation = "La única zona restringida es Z1 y su puerta está abierta en el escenario.";
        }
    }

    requirement <'REQ-OP-004'> REQ_OP_004 {
        doc /* No se entregan piezas sin inspeccionar. */
        @ISO29148 {
            title = "Solo piezas inspeccionadas";
            reqType = "SAFETY";
            priority = "HIGH";
            status = "APPROVED";
            verificationMethod = "ANALYSIS";
            source = "Calidad";
            owner = "equipo-reqexec";
        }
        @ReqExecIR {
            pattern = "SAFETY";
            ears = "The system shall never reach a state where P1 is at S2 and P1 is uninspected.";
            forbidden = "part_location(p1) = s2; not inspected(p1)";
            interpretation = "Se prohíbe el estado en el que P1 está en S2 sin haber sido inspeccionada.";
        }
    }

    requirement <'REQ-OP-005'> REQ_OP_005 {
        doc /* La batería debe mantenerse por encima del 60 %. */
        @ISO29148 {
            title = "Batería mínima 60 %";
            reqType = "OPERATIONAL";
            priority = "MEDIUM";
            status = "APPROVED";
            verificationMethod = "ANALYSIS";
            owner = "equipo-reqexec";
            parent = "REQ-OP-001";
        }
        @ReqExecIR {
            pattern = "STATE_INVARIANT";
            ears = "While carrying out REQ-OP-001, the battery shall remain above 60%.";
            mission = "REQ-OP-001";
            invariant = "battery > 60";
            interpretation = "The requirement imposes a strict lower bound on the battery level throughout mission REQ-OP-001; the value is represented as the integer percentage 60 rather than battery level identifier b6.";
        }
    }

    requirement <'REQ-OP-006'> REQ_OP_006 {
        doc /* No se puede cargar durante la misión. */
        @ISO29148 {
            title = "Sin carga en misión";
            reqType = "OPERATIONAL";
            priority = "MEDIUM";
            status = "APPROVED";
            verificationMethod = "ANALYSIS";
            owner = "equipo-reqexec";
            parent = "REQ-OP-001";
        }
        @ReqExecIR {
            pattern = "ACTION_PROHIBITION";
            ears = "While REQ-OP-001 is in progress, the system shall not perform the charge action.";
            mission = "REQ-OP-001";
            action = "charge";
            interpretation = "La carga está prohibida durante la misión de transportar P1 desde S1 hasta S2 pasando por QC.";
        }
    }

    requirement <'REQ-OP-007'> REQ_OP_007 {
        doc /* La misión de entrega tiene que poder hacerse en como máximo 10 acciones. */
        @ISO29148 {
            title = "Misión en ≤ 10 acciones";
            reqType = "PERFORMANCE";
            priority = "MEDIUM";
            status = "APPROVED";
            verificationMethod = "ANALYSIS";
            owner = "equipo-reqexec";
            parent = "REQ-OP-001";
        }
        @ReqExecIR {
            pattern = "STEP_BOUND";
            ears = "While performing mission REQ-OP-001, the system shall complete the mission in at most 10 actions.";
            mission = "REQ-OP-001";
            maxSteps = 10;
            interpretation = "La misión de llevar P1 desde S1 hasta S2 pasando por QC debe completarse en diez acciones o menos.";
        }
    }

    requirement <'REQ-UX-001'> REQ_UX_001 {
        doc /* La interfaz del robot debe ser intuitiva. */
        @ISO29148 {
            title = "Interfaz intuitiva";
            reqType = "USABILITY";
            priority = "LOW";
            status = "APPROVED";
            verificationMethod = "INSPECTION";
            source = "Operarios";
            owner = "equipo-reqexec";
        }
        @ReqExecIR {
            pattern = "NOT_FORMALIZABLE";
            ears = "The robot interface shall be intuitive.";
            interpretation = "No se puede expresar con el vocabulario del dominio porque no incluye la interfaz del robot ni una variable o propiedad observable que defina o mida la intuitividad.";
        }
    }

}
