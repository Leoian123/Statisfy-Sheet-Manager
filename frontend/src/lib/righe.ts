// Righe in blocco (studio sull'inserimento, piano D): un testo «uno per riga» diventa un elenco di voci da creare
// una dopo l'altra con le chiamate che ci sono già (obiettivi di missione, ranghi di un'organizzazione). Nessuna regola
// di gioco: ogni riga la valida il server come se fosse scritta da sola. Testate in tests/scelta.test.ts.
import { norm } from "./abilita.ts";

/** Una riga letta: il testo e, se finisce con «×3» (o «x3»), il numero. */
export interface RigaLetta { testo: string; quanti: number | null }

/** Le righe non vuote, senza puntini o numeri di elenco in testa («- », «• », «1. », «2) »). Un «×N» o «xN» in fondo,
 *  staccato dal testo, è il numero della riga (il conteggio di un obiettivo, i posti di un rango). Le righe ripetute
 *  (maiuscole e accenti a parte) si tengono una volta. `errori` dice quali righe non vanno, con il loro numero.
 *  `numeri` falso = le righe non portano un numero: «×3» resta nel testo. */
export function leggiRighe(testo: string, maxLen = 300, numeri = true): { righe: RigaLetta[]; errori: string[] } {
  const righe: RigaLetta[] = [];
  const errori: string[] = [];
  const viste = new Set<string>();
  testo.split(/\r?\n/).forEach((grezza, i) => {
    let t = grezza.replace(/\s+/g, " ").trim().replace(/^(?:[-*•·]|\d{1,3}[.)])\s+/, "").trim();
    if (!t) return;
    let quanti: number | null = null;
    const m = numeri && /^(.*\S)\s+[×xX]\s?(\d+)$/.exec(t);
    if (m) {
      quanti = Number(m[2]);
      t = m[1].trim();
      if (!Number.isInteger(quanti) || quanti < 1) { errori.push(`Riga ${i + 1}: il numero dopo «×» è un intero da 1 in su.`); return; }
    }
    if (t.length > maxLen) { errori.push(`Riga ${i + 1}: è più lunga di ${maxLen} caratteri.`); return; }
    const k = norm(t);
    if (viste.has(k)) return;
    viste.add(k);
    righe.push({ testo: t, quanti });
  });
  return { righe, errori };
}
