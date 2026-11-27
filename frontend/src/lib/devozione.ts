// La devozione (D137): funzioni pure per la scheda e la schermata del PNG. Nessuna regola di gioco: che cosa un dio dà
// ai numeri lo calcola il server. Testate in tests/devozione.test.ts.
import type { Devozione } from "../api/devozione.ts";
import { testiStatistiche } from "./statisticheFonte.ts";

/** Un dio fra cui il Master sceglie: basta che abbia id, nome e stato. */
export interface DioScelta { id: number; nome: string; archiviata: boolean }

/** Perché quel dio non si può scegliere per questo portatore; "" se si può. */
export function motivoNonDevoto(dio: DioScelta, devozioni: Devozione[] | undefined): string {
  if (dio.archiviata) return "Archiviato: riportalo nel catalogo prima.";
  if ((devozioni ?? []).some((d) => d.dio_id === dio.id)) return "È già suo devoto.";
  return "";
}

/** Ciò che il dio dà a chi gli è devoto, da leggere: le statistiche che dà, poi le concessioni. */
export function cosaDa(d: Devozione): string[] {
  return [...testiStatistiche(d.statistiche), ...d.concessioni.map((c) => c.testo)];
}
