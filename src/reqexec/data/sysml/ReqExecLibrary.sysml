// Biblioteca de metadatos de ReqExec para SysML v2 (OMG).
// ISO29148: atributos de requisito de ISO/IEC/IEEE 29148:2018.
// ReqExecIR: parte formal verificable por planificación (IR de ReqExec).
package ReqExecLibrary {
    private import ScalarValues::*;

    metadata def ISO29148 {
        doc /* Atributos de requisito según ISO/IEC/IEEE 29148:2018. */
        attribute title : String;
        attribute reqType : String;
        attribute priority : String;
        attribute status : String;
        attribute verificationMethod : String;
        attribute rationale : String;
        attribute source : String;
        attribute owner : String;
        attribute parent : String;
        attribute tags : String;
    }

    metadata def ReqExecIR {
        doc /* Representación intermedia verificable (patrón + condiciones), ver reqexec.model. */
        attribute pattern : String;
        attribute ears : String;
        attribute mission : String;
        attribute goal : String;
        attribute forbidden : String;
        attribute invariant : String;
        attribute action : String;
        attribute maxSteps : Integer;
        attribute interpretation : String;
    }
}
