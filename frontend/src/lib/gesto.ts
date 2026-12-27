import type { TipoPortatore } from "./portatori.ts";
/* Il gesto unico (D224): chi usa quale abilità su quali bersagli, stimato o applicato. Qui solo ciò che non dipende
   dalla pagina: la forma delle entità, il lato proposto per un bersaglio, il testo di una stima. Il conto lo fa il
   server con il motore; il client non rifà nulla. */
import type { Risposte } from "../api/generated/tipi";

export type TipoEntita = TipoPortatore | "voce";

export type EntitaGesto = Risposte["EntitaGesto"];

/** Un bersaglio come lo riceve il server: un'entità della lista, oppure «a voce». `lato` = da che parte sta rispetto
 *  a chi agisce; vuoto = quello dell'abilità. */
export interface BersaglioGesto {
  tipo: TipoEntita; id?: number; lato?: "alleato" | "nemico";
  nome?: string; hp?: number; difesa?: number; evasione?: number; resistenza?: number;
  livello?: number; rarita?: string; taglia?: string;
}

/** Il lato dell'abilità (dal suo primo effetto). */
export type LatoAbilita = "se" | "alleato" | "nemico" | "qualsiasi" | "pet" | "oggetto";

/** La chiave di un'entità nella pagina («pg:1», «voce»). */
export const chiaveEntita = (b: { tipo: TipoEntita; id?: number }): string => (b.tipo === "voce" ? "voce" : `${b.tipo}:${b.id}`);

/** Il lato proposto per un bersaglio scelto: un PG sta con chi agisce, il resto contro, salvo un'abilità solo per
 *  alleati (allora è un alleato chiunque sia). Il giocatore e il Master possono sempre cambiarlo. */
export function latoProposto(tipo: TipoEntita, lato: LatoAbilita): "alleato" | "nemico" {
  if (lato === "se" || lato === "alleato" || lato === "pet") return "alleato";
  if (lato === "nemico") return "nemico";
  return tipo === "pg" ? "alleato" : "nemico";
}

/** «Lv 60–119», «Lv 500+»: il livello plausibile di un avversario (D243). */
export const testoFascia = ([da, a]: [number, number | null]): string => (a == null ? `Lv ${da}+` : `Lv ${da}–${a}`);

/** Serve scegliere un bersaglio? Non per ciò che si fa su di sé o su un oggetto (D714: quello si sceglie a parte). */
export const serveBersaglio = (lato: LatoAbilita): boolean => lato !== "se" && lato !== "oggetto";
/** Le copie su cui si può usare un'abilità: tutte quelle che ha con sé, tranne l'oggetto che sta usando (`ogg:<id>`). */
export const copieDaScegliere = <T extends { id: number }>(copie: T[], abilita: string): T[] => copie.filter((c) => abilita !== `ogg:${c.id}`);
/** Il nome di una copia fra le scelte: il numero distingue due copie uguali, e di una pila se ne prende una. */
export const nomeCopia = (c: { id: number; nome: string; quantita: number }): string =>
  `${c.nome}${c.quantita > 1 ? ` ×${c.quantita} (ne prende una)` : ""} · n. ${c.id}`;

const ni = (n: unknown) => Math.round(Number(n) || 0).toLocaleString("it-IT");

/** «120–180 danno, 0–5 cura»: la stima di un bersaglio da leggere. */
export function testoStima(s: Record<string, [number, number]>): string {
  return Object.entries(s)
    .map(([k, [lo, hi]]) => `${lo === hi ? ni(lo) : `${ni(lo)}–${ni(hi)}`} ${k}`)
    .join(", ");
}

/** Aggiunge o toglie un bersaglio dalla scelta (una volta sola per entità). Con un limite (`max`, quanti bersagli
 *  raggiunge l'abilità) il nuovo prende il posto del più vecchio: con un'abilità a bersaglio singolo toccare un altro
 *  bersaglio lo cambia. */
export function alterna(scelti: BersaglioGesto[], b: BersaglioGesto, max?: number | null): BersaglioGesto[] {
  const k = chiaveEntita(b);
  if (scelti.some((x) => chiaveEntita(x) === k)) return scelti.filter((x) => chiaveEntita(x) !== k);
  const nuovi = [...scelti, b];
  return max && max > 0 && nuovi.length > max ? nuovi.slice(nuovi.length - max) : nuovi;
}
