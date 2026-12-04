// Una data di gioco scritta in un modulo (D380): anno, mese, giorno e ora nel calendario principale, trasformati in
// secondi dell'orologio da lib/calendario.ts (`secondi`). Senza calendari, giorno dall'apertura e ora, come prima.
import { useState } from "react";
import "../styles/datagioco.css";
import { data, principale, secondi } from "../lib/calendario";
import { giornoDi, oraDi, secondiOrologio } from "../lib/missioni";

const HHMM = /^(\d{1,2})(?:[:.](\d{1,2}))?$/;

/** I secondi dell'orologio della data scritta, null se non è valida. */
function leggi(anno: string, mese: string, giorno: string, hhmm: string): number | null {
  const p = principale();
  const m = HHMM.exec(hhmm.trim());
  if (!p || !m || !anno.trim() || !giorno.trim()) return null;
  return secondi(p, Number(anno), Number(mese), Number(giorno), Number(m[1]), Number(m[2] ?? 0));
}

/** I campi di una data di gioco, dentro un modulo che li contiene. `ora` = il valore di partenza (secondi
 *  dell'orologio); `onChange` riceve i secondi nuovi, o null se la data scritta non c'è. */
export function DataGioco({ ora, onChange, disabled, etichetta = "Quando" }: {
  ora: number; onChange: (secondi: number | null) => void; disabled?: boolean; etichetta?: string;
}) {
  const p = principale();
  const d = p ? data(p, ora) : null;
  const [anno, setAnno] = useState(d ? String(d.anno) : "");
  const [mese, setMese] = useState(d ? String(d.mese.ordine) : "0");
  const [giorno, setGiorno] = useState(d ? String(d.giorno) : String(giornoDi(ora)));
  const [hhmm, setHhmm] = useState(d ? `${String(d.ora).padStart(2, "0")}:${String(d.minuto).padStart(2, "0")}` : oraDi(ora));

  function cambia(a: string, m: string, g: string, h: string) {
    setAnno(a); setMese(m); setGiorno(g); setHhmm(h);
    onChange(p ? leggi(a, m, g, h) : secondiOrologio(g, h));
  }

  if (!p) {
    return (
      <>
        <label className="small">Giorno <input className="input num mi-q" aria-label="Giorno" inputMode="numeric" value={giorno}
          disabled={disabled} onChange={(e) => cambia(anno, mese, e.target.value, hhmm)} /></label>
        <label className="small">Ora <input className="input mi-ora" aria-label="Ora" value={hhmm} placeholder="08:00"
          disabled={disabled} onChange={(e) => cambia(anno, mese, giorno, e.target.value)} /></label>
      </>
    );
  }
  return (
    <span className="dg-data" title={`${etichetta}, nel ${p.nome}`}>
      <input className="input num mi-q" aria-label="Giorno" inputMode="numeric" value={giorno} disabled={disabled}
        onChange={(e) => cambia(anno, mese, e.target.value, hhmm)} />
      <select className="input dg-mese" aria-label="Mese" value={mese} disabled={disabled}
        onChange={(e) => cambia(anno, e.target.value, giorno, hhmm)}>
        {p.mesi.map((m, i) => <option key={m.id} value={i}>{m.nome}</option>)}
      </select>
      <input className="input num dg-anno" aria-label="Anno" inputMode="numeric" value={anno} disabled={disabled}
        onChange={(e) => cambia(e.target.value, mese, giorno, hhmm)} />
      <input className="input mi-ora" aria-label="Ora" value={hhmm} placeholder="08:00" disabled={disabled}
        onChange={(e) => cambia(anno, mese, giorno, e.target.value)} />
    </span>
  );
}

/** Il messaggio di una data non valida, per chi usa DataGioco. */
export const erroreData = (): string =>
  principale() ? "Una data del calendario, dall'apertura dell'MMO in poi, e l'ora come 08:30." : "Giorno intero e ora come 08:30.";
