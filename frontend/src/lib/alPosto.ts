// D683: un'opera al posto della sua base. Chi accetta sceglie quali opere dare per ciò che gli è chiesto; senza una scelta
// partono le copie comuni. Quali opere valgono lo dice il server (`VoceOfferta.opere`): qui solo la logica della scelta.
import type { CopiaOffertaCorpo, DataAlPosto, OperaAlPosto, VoceOfferta } from "../api/offerte.ts";

/** La scelta: quante copie da ogni istanza. */
export type SceltaOpere = Record<number, number>;

/** «Lama di Kaer (Eccelso)»: il nome con la sua qualità, se è un'opera. */
export const conQualita = (x: { nome?: string; qualita?: string | null }): string => `${x.nome ?? ""}${x.qualita ? ` (${x.qualita})` : ""}`;

export const quanteScelte = (s: SceltaOpere): number => Object.values(s).reduce((a, b) => a + b, 0);

/** Spunta o toglie un'opera: prende quante ne servono ancora, fino a quelle della pila. */
export function cambiaScelta(s: SceltaOpere, o: OperaAlPosto, servono: number): SceltaOpere {
  const { [o.istanza_id]: gia, ...resto } = s;
  if (gia) return resto;
  const n = Math.min(o.quantita, servono - quanteScelte(resto));
  return n > 0 ? { ...resto, [o.istanza_id]: n } : resto;
}

/** Le copie da mandare con l'accettazione; un'opera che non c'è più non si manda. */
export function copieScelte(voci: VoceOfferta[], scelte: Record<number, SceltaOpere>): CopiaOffertaCorpo[] {
  return voci.flatMap((v) => (v.opere ?? []).flatMap((o) => {
    const n = v.id != null ? scelte[v.id]?.[o.istanza_id] : undefined;
    return n ? [{ voce_id: v.id as number, istanza_id: o.istanza_id, quantita: n }] : [];
  }));
}

/** Che cosa parte con la scelta di adesso, o quante copie mancano. `comuni` = quante copie comuni ha chi dà. */
export function esitoScelta(servono: number, comuni: number, s: SceltaOpere): { testo: string; manca: boolean } {
  const n = quanteScelte(s), resto = servono - n;
  if (resto > comuni) return { testo: `Ne servono ${servono}: ${n ? "con le scelte " : ""}${resto - comuni === 1 ? "ne manca" : "ne mancano"} ${resto - comuni}.`, manca: true };
  if (!n) return { testo: "Senza una scelta parte la copia comune.", manca: false };
  return { testo: resto ? `Parti con ${n} a scelta e ${resto} comun${resto === 1 ? "e" : "i"}.` : "Parte solo ciò che hai scelto.", manca: false };
}

/** «al suo posto: 1 × Lama di Kaer (Eccelso)»; vuoto se è passato ciò che era chiesto. */
export const testoAlPosto = (xx: DataAlPosto[] | null | undefined): string =>
  xx?.length ? `al suo posto: ${xx.map((x) => `${x.quantita} × ${conQualita(x)}`).join(", ")}` : "";
