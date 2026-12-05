// D449: i controlli dell'editor delle fasce del backlash, gli stessi del server (app/backlash.py, `imposta_fasce`).

/** Le soglie che il Master scrive salgono lungo la scala (D449): il primo problema, o null. */
export function sogliaFuoriOrdine(fasce: { chiave: string; soglia: number | null }[]): string | null {
  const con = fasce.filter((f) => f.soglia != null) as { chiave: string; soglia: number }[];
  for (let i = 1; i < con.length; i++) {
    if (con[i].soglia < con[i - 1].soglia) return `La fascia ${con[i].chiave} non può stare sotto la fascia ${con[i - 1].chiave}.`;
  }
  return null;
}
