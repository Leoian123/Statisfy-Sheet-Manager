// Come si legge ciò che un personaggio sa di un luogo (D595). Niente qui dice che una cosa è superata: si vede la data.
import type { LuogoNoto, LuogoVoce } from "../api/luoghi";
import { testoBreve } from "./calendario.ts";

/** Da quando e da dove lo sa: «lo vede adesso», «3 marzo · visto», «notizia del 3 marzo · saputo da…». */
export function daDoveLuogo(v: LuogoVoce): string {
  if (v.adesso) return "lo vede adesso";
  return `${v.saputo != null ? "notizia del " : ""}${testoBreve(v.ora)} · ${v.come}${v.da ? `: ${v.da}` : ""}`;
}

/** Le voci da mostrare: «Il luogo» senza altro che il nome ripete il titolo, e serve solo se non ne sa altro. */
export const vociLuogo = (l: LuogoNoto): LuogoVoce[] => {
  const dette = l.voci.filter((v) => v.campo !== "" || v.testo !== "");
  return dette.length ? dette : l.voci.slice(0, 1);
};

export function filtraLuoghi(luoghi: LuogoNoto[], q: string): LuogoNoto[] {
  const t = q.trim().toLowerCase();
  return luoghi.filter((l) => !t || l.nome.toLowerCase().includes(t) || l.voci.some((v) => v.testo.toLowerCase().includes(t)));
}
