// D719: come si scrive ciò che un PG sta studiando.
import type { ApreCorpo, StudioAperto } from "../api/studio";
import { durataCirca } from "./format.ts";
import { testoDurata } from "./riposo.ts";

/** Sotto il minuto si contano i turni di scontro. */
export const testoLetto = (s: number) => (s < 60 ? durataCirca(s) : testoDurata(Math.round(s / 60) * 60));

/** «Tomo del Gelo · studia Criomanzia · letto per 2 ore» */
export function testoAperto(a: Pick<StudioAperto, "oggetto" | "abilita" | "letto_s">): string {
  return [a.oggetto, a.abilita ? `studia ${a.abilita}` : "legge e basta", a.letto_s ? `letto per ${testoLetto(a.letto_s)}` : "appena aperto"].join(" · ");
}

/** Il dettaglio per il tooltip: quanto capisce, perché non insegna più, che cosa lo trattiene. */
export function dettaglioAperto(a: Pick<StudioAperto, "capito" | "finito" | "trattenuto">): string {
  return [a.capito != null ? `Ne capisce il ${a.capito}%.` : "", a.finito ?? "",
    a.trattenuto ? "Qualcosa non lo lascia chiudere: lo chiudi solo tu." : "",
    "Tutto il tempo che passa per lui conta come studio. Finché resta aperto vale ciò che l'oggetto fa a chi lo studia."].filter(Boolean).join("\n");
}

/** Il corpo di «Apri» dalla scelta: `copia` = una sua, `altro` = un oggetto non suo (vince, se c'è); null = manca la scelta. */
export function corpoApri(copia: string, altro: string, abilita: string): ApreCorpo | null {
  if (!copia && !altro) return null;
  return { ...(altro ? { oggetto_id: Number(altro) } : { copia_id: Number(copia) }), ...(abilita ? { abilita_id: Number(abilita) } : {}) };
}
