// Meccanica strutturata delle abilità (backend: app/mech.py). Il vocabolario completo (etichette italiane,
// modelli, catalogo degli status) arriva da GET /forge/meta → `mech` (solo Master).
import type { Risposte } from "./generated/tipi";

export type MechEvent = Risposte["MechEvent"];
export type MechSide = Risposte["MechSide"];
export type MechShape = Risposte["MechShape"];
export type MechReach = Risposte["MechReach"];
export type MechOp = Risposte["MechOp"];
export type MechBase = Risposte["MechBase"];
export type MechKind = Risposte["MechKind"];
export type MechTiming = Risposte["MechTiming"];
export type MechActionSlot = Risposte["MechActionSlot"];
export type MechDuration = Risposte["MechDuration"];
export type MechTrigger = Risposte["MechTrigger"];
export type MechTarget = Risposte["MechTarget"];
export type MechFormula = Risposte["MechFormula"];
export type MechCondition = Risposte["MechCondition"];
export type MechScaling = Risposte["MechScaling"];
export type MechApplication = Risposte["MechApplication"];
export type MechAction = Risposte["MechAction"];
export type MechEffect = Risposte["MechEffect"];
export type MechCost = Risposte["MechCost"];
export type MechCdUnit = Risposte["MechCdUnit"];
/** Costi che non sono una risorsa. */
export const SPECIAL_COSTS = new Set(["stack", "cariche"]);
/** Vero se il costo è in una risorsa del catalogo (qualunque: nessun elenco fisso). */
export const isResourceCost = (risorsa: string) => !SPECIAL_COSTS.has(risorsa);
export type Mech = Risposte["Mech"];
export type MechTemplate = Risposte["MechTemplate"];
export type StatusMech = Risposte["StatusMech"];
export type VoceMech = Risposte["VoceMech"];
export type CatalogoVoci = Risposte["CatalogoVoci"];
export type VociMech = Risposte["VociMech"];
export type MechVocabulary = Risposte["MechVocabulary"];
