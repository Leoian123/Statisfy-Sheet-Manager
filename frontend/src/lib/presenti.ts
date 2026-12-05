// I presenti sullo stesso asse (D470): la posizione di ogni cursore, la frontiera, lo scarto a parole. Funzioni pure.

const UNITA: [number, string][] = [[86400, "g"], [3600, "h"], [60, "min"]];

/** Uno scarto in secondi a parole brevi: «2 g 3 h», «40 min», «—» se è zero. */
export function scartoBreve(s: number | null | undefined): string {
  if (s == null) return "";
  let r = Math.abs(Math.trunc(s));
  if (r < 60) return "—";
  const parti: string[] = [];
  for (const [q, u] of UNITA) {
    if (parti.length === 2) break;
    const n = Math.floor(r / q);
    if (n > 0) { parti.push(`${n} ${u}`); r -= n * q; } else if (parti.length) break;
  }
  return (s < 0 ? "−" : "+") + parti.join(" ");
}

/** La posizione (0–100 %) di ogni ora sull'asse che va dalla più piccola alla più grande fra `ore` (con l'orologio e
 *  la frontiera dentro). Tutte uguali: tutte al centro. */
export function posizioni(ore: number[]): (o: number) => number {
  const min = Math.min(...ore), max = Math.max(...ore);
  if (!ore.length || max === min) return () => 50;
  return (o) => Math.round(((o - min) / (max - min)) * 1000) / 10;
}

/** Chi parla di un contatto, in una riga: «Eric (alle …) su Fra' Teodoro, già vissuto da Kelvin fino a …». */
export function testoContatto(c: { pg: { nome: string }; altro: { nome: string }; entita: { nome: string };
  calendario: { presente: string; presente_altro: string }; modo?: "tocco" | "lettura" }): string {
  // D481: una lettura dice che ha solo guardato
  const verbo = c.modo === "lettura" ? "guarda" : "su";
  return `${c.pg.nome} (${c.calendario.presente}) ${verbo} ${c.entita.nome || "un'entità"}, già vissuto da ${c.altro.nome} fino a ${c.calendario.presente_altro}`;
}
