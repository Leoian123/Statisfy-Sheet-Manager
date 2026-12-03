// Status addosso: ciò che serve a mostrarli e che non ha bisogno del server.
import type { StatusAddosso } from "../api/types";

/** Da dove viene uno status addosso (D55), in una riga per il tooltip; vuoto se non è stato registrato. */
export function origineStatus(s: Pick<StatusAddosso, "veicolo" | "origine_abilita" | "usata_da">): string {
  if (s.veicolo === "abilita") return `Da «${s.origine_abilita || "un'abilità"}»${s.usata_da ? `, usata da ${s.usata_da}` : ""}`;
  if (s.veicolo === "mano") return "Dato dal Master";
  if (s.veicolo === "sistema") return "Applicato dal programma (morte, combinazione, soglia)";
  return "";
}
