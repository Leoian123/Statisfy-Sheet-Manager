/* La reputazione come ricompensa di una missione (D335), nell'editor delle missioni del Master: un obiettivo fatto o
   il finale raggiunto danno (o tolgono) reputazione a ognuno dei PG che incassano, verso il committente del finale
   (se è un PNG) o verso un'entità scelta per id. */
import { useState } from "react";
import {
  bozzaRepMissione, erroreRepMissione, repMissioneDa, testoRepMissione, type BozzaRepMissione, type RepMissione,
} from "../../lib/organizzazioniMaster";
import { InlineError, Loading } from "../Status";
import { SceltaBersaglio, useBersagli } from "./Comuni";
import "../../styles/regniMaster.css";
import "../../styles/organizzazioniMaster.css";

const COMMITTENTE = [{ value: "committente", nome: "Il committente del finale (se è un PNG)" }];

/** Le righe come si scrivono; `onChange` riceve le bozze, il modulo che le contiene le controlla con `erroreRepMissione`. */
export function RepMissioneEditor({ righe, onChange, disabled }: { righe: BozzaRepMissione[]; onChange: (r: BozzaRepMissione[]) => void; disabled?: boolean }) {
  const { bersagli, errore } = useBersagli();
  const cambia = (i: number, r: Partial<BozzaRepMissione>) => onChange(righe.map((x, j) => (j === i ? { ...x, ...r } : x)));
  if (errore) return <InlineError message={errore} />;
  if (!bersagli) return <Loading />;
  return (
    <div className="mi-blocco">
      {righe.map((r, i) => (
        <div key={i} className="rg-riga-mod">
          <SceltaBersaglio bersagli={bersagli} value={r.verso} onChange={(v) => cambia(i, { verso: v })} label={`Reputazione ${i + 1}: verso`} extra={COMMITTENTE} disabled={disabled} />
          <input className="input num mi-q" aria-label={`Reputazione ${i + 1}: quanto`} title="Positivo la dà, negativo la toglie" inputMode="numeric" placeholder="+5"
            value={r.valore} disabled={disabled} onChange={(e) => cambia(i, { valore: e.target.value })} />
          <button type="button" className="btn ghost icon" aria-label={`Togli la reputazione ${i + 1}`} title="Togli" disabled={disabled}
            onClick={() => onChange(righe.filter((_, j) => j !== i))}>✕</button>
        </div>
      ))}
      <div><button type="button" className="btn ghost tv-mini" disabled={disabled} onClick={() => onChange([...righe, bozzaRepMissione()])}>+ Reputazione</button></div>
    </div>
  );
}

/** La reputazione di un obiettivo: un pulsante nella riga che apre il piccolo modulo; si salva da sé. */
export function RepObiettivo({ righe, busy, onSalva }: { righe: RepMissione[]; busy: boolean; onSalva: (r: { verso: string; id?: number; valore: number }[]) => unknown }) {
  const [aperto, setAperto] = useState(false);
  const [bozze, setBozze] = useState<BozzaRepMissione[]>([]);
  const errore = erroreRepMissione(bozze);
  return (
    <>
      <button type="button" className={`btn ghost tv-mini${righe.length ? " og-rep-si" : ""}`} disabled={busy} aria-expanded={aperto}
        title={righe.length ? `Fatto, dà: ${righe.map(testoRepMissione).join("; ")}` : "Reputazione data o tolta quando l'obiettivo è fatto (D335)"}
        onClick={() => { setBozze(righe.map(bozzaRepMissione)); setAperto(!aperto); }}>Rep.{righe.length ? ` ${righe.length}` : ""}</button>
      {aperto && (
        <div className="og-rep-ob">
          <RepMissioneEditor righe={bozze} onChange={setBozze} disabled={busy} />
          <div className="row">
            {errore && <span className="hint bad" role="alert">{errore}</span>}
            <span className="spacer" />
            <button type="button" className="btn ghost tv-mini" onClick={() => setAperto(false)}>Annulla</button>
            <button type="button" className="btn primary tv-mini" disabled={busy || !!errore}
              onClick={async () => { if ((await onSalva(repMissioneDa(bozze))) !== false) setAperto(false); }}>Salva</button>
          </div>
        </div>
      )}
    </>
  );
}
