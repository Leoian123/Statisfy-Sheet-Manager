import type { TipoPortatore } from "./portatori.ts";
/* Il gesto unico (D224): chi usa quale abilità su quali bersagli, stimato o applicato. Qui solo ciò che non dipende
   dalla pagina: la forma delle entità, il lato proposto per un bersaglio, il testo di una stima. Il conto lo fa il
   server con il motore; il client non rifà nulla. */

export type TipoEntita = TipoPortatore | "voce";

/** Una voce della lista unica delle entità (PG, PNG, esemplari di creature). */
export interface Entita {
  tipo: Exclude<TipoEntita, "voce">; id: number; nome: string; livello: number | null; sotto: string; hp: number | null; hp_max: number | null;  // null: un avversario visto da un giocatore (D231, D243)
  /** D243: il livello plausibile che vede il giocatore, la fascia della scala ([da, a], a = null per l'ultima). */
  fascia?: [number, number | null];
  /** D371: la vita a parole (Illeso, Ferito, Gravemente ferito, A terra), per chi non la vede esatta. */
  stato_vita?: string;
  /** D354: i gradi (0 nulla … 4 intero) con cui la vede chi guarda; assente = tutto. */
  vista?: Record<string, number>;
}

/** Un bersaglio come lo riceve il server: un'entità della lista, oppure «a voce». `lato` = da che parte sta rispetto
 *  a chi agisce; vuoto = quello dell'abilità. */
export interface BersaglioGesto {
  tipo: TipoEntita; id?: number; lato?: "alleato" | "nemico";
  nome?: string; hp?: number; difesa?: number; evasione?: number; resistenza?: number;
  livello?: number; rarita?: string; taglia?: string;
}

/** Il lato dell'abilità (dal suo primo effetto). */
export type LatoAbilita = "se" | "alleato" | "nemico" | "qualsiasi" | "pet";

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

/** Serve scegliere un bersaglio? Non per ciò che si fa su di sé. */
export const serveBersaglio = (lato: LatoAbilita): boolean => lato !== "se";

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
