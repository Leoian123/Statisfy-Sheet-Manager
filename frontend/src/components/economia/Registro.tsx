/*
 * Economia · Registro (D609, D620–D623; A011 §5). Il Master vede tutti gli scambi, ciascuno i suoi. Ogni riga dice
 * chi, dove, quando, per quale causa e a quale valore; aperta, mostra i movimenti e le righe del prezzo. «Annulla» c'è
 * quando il server dice che si può; quando no, c'è il motivo, e per uno scambio non più ultimo la proposta dello
 * scambio contrario al prezzo di oggi.
 */
import { useCallback, useState } from "react";
import { errorText } from "../../api/client";
import { economiaApi, type MovimentoRegistro, type Registro as Dati, type ScambioContrario, type ScambioRegistro } from "../../api/economia";
import { useAppData } from "../../auth/AppData";
import { causaScambio, gruppiRighe, importo, statoScambio, testoMovimento, testoValore, titoloScambio } from "../../lib/economia";
import { testoOrologio } from "../../lib/missioni";
import { usePolling } from "../../lib/usePolling";
import { InlineError, Loading } from "../Status";
import { useToast } from "../Toast";

const quando = (x: { ora_gioco: number | null; at: string }) => (x.ora_gioco != null ? testoOrologio(x.ora_gioco) : new Date(x.at).toLocaleString("it-IT"));

function RigaScambio({ s, aperto, apri, onAnnulla, onContrario }: {
  s: ScambioRegistro; aperto: boolean; apri: () => void; onAnnulla: (s: ScambioRegistro) => void; onContrario: (c: ScambioContrario) => void;
}) {
  const stato = statoScambio(s);
  return (
    <li className={`ec-reg-riga${stato === "annullato" ? " is-annullato" : ""}`}>
      <button type="button" className="ec-reg-h" aria-expanded={aperto} onClick={apri}>
        <span className="ec-reg-t small">{titoloScambio(s)}</span>
        {stato === "annullato" && <span className="chip muted" title={`Annullato dallo scambio n. ${s.annullato_da}`}>annullato</span>}
        {stato === "annullamento" && <span className="chip warn" title={`Rifà all'indietro lo scambio n. ${s.annulla_scambio_id}`}>annullamento</span>}
        <span className="xs muted ec-reg-q">{quando(s)}</span>
      </button>
      <div className="xs muted">n. {s.id} · {causaScambio(s)} · {testoValore(s.valore, s.senza_valore)}
        {s.prezzo != null && <> · conguaglio {importo(Math.abs(s.prezzo))}</>}</div>
      {aperto && <div className="ec-reg-d stack">
        <ul className="ec-mov">{s.movimenti.map((m) => <li key={m.id} className="small">{testoMovimento(m)}{m.valore != null && <span className="xs muted"> · {importo(m.valore)} l'uno</span>}</li>)}</ul>
        {s.righe.length > 0 && <div className="ec-righe scroll-y">
          {gruppiRighe(s.righe).map((g, i) => (
            <div key={`${g.passo}-${i}`} className="ec-passo">
              <span className="label">{g.nome}</span>
              {g.righe.map((r, j) => <div key={j} className="ec-riga small"><span className="ec-riga-t">{r.testo}</span>
                {r.effetto && <span className="muted xs">{r.effetto}</span>}<span className="ec-num">{r.totale != null ? importo(r.totale) : ""}</span></div>)}
            </div>))}
        </div>}
        {s.annulla.si_puo
          ? <div className="row"><button type="button" className="btn tv-mini" onClick={() => onAnnulla(s)}>Annulla lo scambio</button>
            <span className="xs muted">Tutto torna com'era; il registro tiene tutte e due le righe.</span></div>
          : stato == null && s.annulla.motivo && <p className="xs muted">{s.annulla.motivo}</p>}
        {s.annulla.contrario && <div className="row"><button type="button" className="btn tv-mini" onClick={() => onContrario(s.annulla.contrario as ScambioContrario)}>Proponi lo scambio contrario</button>
          <span className="xs muted">Al prezzo di oggi.</span></div>}
      </div>}
    </li>
  );
}

const RigaMovimento = ({ m }: { m: MovimentoRegistro }) => (
  <li className="ec-reg-riga"><div className="ec-reg-h"><span className="ec-reg-t small">{testoMovimento(m)}</span><span className="xs muted ec-reg-q">{quando(m)}</span></div>
    <div className="xs muted">{m.causa_nome} · {m.valore != null ? `vale ${importo(m.valore * m.quantita)}` : "senza valore"}</div></li>
);

export function Registro({ pgId, master, onContrario, giro }: { pgId: number | null; master: boolean; onContrario: (c: ScambioContrario) => void; giro: number }) {
  const { chars, refreshChars } = useAppData();
  const toast = useToast();
  const [dati, setDati] = useState<Dati | null>(null);
  const [filtro, setFiltro] = useState("");
  const [aperto, setAperto] = useState<number | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const di = master ? (filtro ? Number(filtro) : null) : pgId;

  const leggi = useCallback(async () => {
    try { setDati(await economiaApi.registro(di)); setErr(null); } catch (e) { setErr(errorText(e)); }
  }, [di]);
  usePolling(leggi, 15000, [leggi, giro]);

  async function annulla(s: ScambioRegistro) {
    setErr(null);
    try {
      const r = await economiaApi.annulla(s.id);
      toast("REGISTRO", r.note.slice(0, 6), { gold: true });
      await leggi(); refreshChars();
    } catch (e) { setErr(errorText(e)); void leggi(); }
  }

  if (!master && pgId == null) return <p className="small muted">Serve un personaggio per leggere il suo registro.</p>;
  return (
    <div className="ec-registro stack">
      {master && <div className="field ec-filtro"><label className="label" htmlFor="ec-reg-pg">Di chi</label>
        <select className="input" id="ec-reg-pg" value={filtro} onChange={(e) => setFiltro(e.target.value)}>
          <option value="">tutti</option>{(chars ?? []).map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</select></div>}
      <InlineError message={err} />
      {dati == null ? <Loading /> : <>
        <span className="label">Scambi ({dati.scambi.length})</span>
        {dati.scambi.length === 0 ? <p className="small muted">Nessuno scambio.</p>
          : <ul className="ec-reg scroll-y">{dati.scambi.map((s) => <RigaScambio key={s.id} s={s} aperto={aperto === s.id} apri={() => setAperto(aperto === s.id ? null : s.id)} onAnnulla={annulla} onContrario={onContrario} />)}</ul>}
        <span className="label" title="Ciò che il Master ha dato a mano, un bottino, un consumo, una rettifica: non sono scambi e non si annullano da qui">Altri movimenti ({dati.movimenti.length})</span>
        {dati.movimenti.length === 0 ? <p className="small muted">Nessun movimento fuori da uno scambio.</p>
          : <ul className="ec-reg ec-reg-mov scroll-y">{dati.movimenti.map((m) => <RigaMovimento key={m.id} m={m} />)}</ul>}
      </>}
    </div>
  );
}
