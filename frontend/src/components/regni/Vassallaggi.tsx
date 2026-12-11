/* I vassallaggi (D293, D306): un titolare (PG, PNG o regno) è vassallo di un altro, un signore alla volta e senza
   cicli; il dominio del vassallo conta anche per chi sta sopra. Il contratto dice che cosa si deve, quanto e ogni
   quanto (un innesco a ricorrenza); rotto il vassallaggio, il contratto si ferma e resta la storia. */
import { useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { regniApi, type Vassallaggio } from "../../api/regni";
import { chiConTipo, quando } from "../../lib/regniMaster";
import { InlineError, Loading } from "../Status";
import { Win } from "../Win";
import { SceltaChi, chiDa, useAzione, type Dati } from "./Comuni";
import { Inneschi } from "./Inneschi";
import { conferma } from "../../lib/conferma";

export function VassallaggiVista({ dati, onCambiato }: { dati: Dati; onCambiato: () => void }) {
  const [righe, setRighe] = useState<Vassallaggio[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [aperto, setAperto] = useState<number | null>(null);
  const [rotti, setRotti] = useState(false);
  const { busy, run, toast } = useAzione();
  const carica = () => regniApi.vassallaggi().then((x) => { setRighe(x); setErr(null); }).catch((e) => setErr(errorText(e)));
  useEffect(() => { carica(); }, []);
  const fai = async <T,>(fn: () => Promise<T>, fatto: string) => {
    const x = await run(fn);
    if (x !== undefined) { await carica(); onCambiato(); toast("REGNI", [fatto]); }
    return x !== undefined;
  };
  const visibili = (righe ?? []).filter((v) => rotti || v.in_corso);

  return (
    <div className="ab-pagina mi-pagina">
      <div className="ab-lato">
        <Win title="Vassallaggi" right={<label className="ab-check small"><input type="checkbox" checked={rotti} onChange={(e) => setRotti(e.target.checked)} /> anche i rotti</label>}>
          <InlineError message={err} />
          {!righe ? (!err && <Loading />) : visibili.length === 0 ? <p className="small muted">Nessun vassallaggio{rotti ? "" : " in corso"}.</p> : (
            <ul className="rg-righe scroll-y rg-lunga">
              {visibili.map((v) => (
                <li key={v.id} className={`rg-blocco${aperto === v.id ? " aperta" : ""}${v.in_corso ? "" : " rg-finita"}`}>
                  <button type="button" className="rg-testa" aria-expanded={aperto === v.id} onClick={() => setAperto(aperto === v.id ? null : v.id)}
                    title={`${chiConTipo(v.vassallo)} è vassallo di ${chiConTipo(v.signore)}\nDal ${quando(v.dall_ora)}${v.all_ora != null ? ` al ${quando(v.all_ora)} (rotto)` : ""}${v.nota ? `\n${v.nota}` : ""}`}>
                    <span className="rg-riga-t">{v.vassallo?.nome ?? "?"} → {v.signore?.nome ?? "?"}</span>
                    <span className="small muted rg-taglia">{v.in_corso ? `dal ${quando(v.dall_ora)}` : `rotto ${quando(v.all_ora)}`}</span>
                    {v.contratto.some((i) => i.scattato > 0) && <span className="chip warn">dovuto</span>}
                    {v.contratto.length > 0 && <span className="chip muted">{v.contratto.length} {v.contratto.length === 1 ? "clausola" : "clausole"}</span>}
                  </button>
                  {aperto === v.id && (
                    <div className="mi-dentro">
                      <span className="label">Contratto</span>
                      {v.in_corso
                        ? <Inneschi inneschi={v.contratto} dati={dati} di={{ tipo: "vassallaggio", id: v.id }} onCambiato={() => { carica(); onCambiato(); }} />
                        : <p className="small muted">Rotto: il contratto non ricorre più{v.contratto.length ? ` (${v.contratto.length} clausole ferme)` : ""}.</p>}
                      <div className="row">
                        {v.in_corso && <button type="button" className="btn ghost rg-mini" disabled={busy} title="Finisce adesso; resta come storia, il contratto si ferma"
                          onClick={async () => { if (await conferma("Rompere il vassallaggio adesso?")) fai(() => regniApi.rompiVassallaggio(v.id), "Vassallaggio rotto."); }}>Rompi</button>}
                        <span className="spacer" />
                        <button type="button" className="btn danger rg-mini" disabled={busy} title="Per un errore: anche dalla storia"
                          onClick={async () => { if (await conferma("Eliminare il vassallaggio, anche dalla storia? Per una rottura usa «Rompi».")) fai(() => regniApi.eliminaVassallaggio(v.id), "Vassallaggio eliminato."); }}>Elimina</button>
                      </div>
                    </div>
                  )}
                </li>
              ))}
            </ul>
          )}
        </Win>
      </div>
      <div className="ab-lato">
        <Win title="Nuovo vassallaggio">
          <NuovoVassallaggio dati={dati} busy={busy} onCrea={(a, b, nota) => fai(() => regniApi.creaVassallaggio(a, b, nota), "Vassallaggio stipulato.")} />
        </Win>
      </div>
    </div>
  );
}

function NuovoVassallaggio({ dati, busy, onCrea }: {
  dati: Dati; busy: boolean; onCrea: (a: NonNullable<ReturnType<typeof chiDa>>, b: NonNullable<ReturnType<typeof chiDa>>, nota: string) => Promise<boolean>;
}) {
  const [vassallo, setVassallo] = useState("");
  const [signore, setSignore] = useState("");
  const [nota, setNota] = useState("");
  const a = chiDa(vassallo), b = chiDa(signore);
  return (
    <form className="mi-def" onSubmit={async (e) => {
      e.preventDefault();
      if (a && b && await onCrea(a, b, nota.trim())) { setVassallo(""); setSignore(""); setNota(""); }
    }}>
      <label className="field"><span className="label">Vassallo</span>
        <SceltaChi dati={dati} tipi={["npc", "pg", "creatura", "regno"]} value={vassallo} onChange={setVassallo} label="Vassallo" disabled={busy} /></label>
      <label className="field"><span className="label">Signore</span>
        <SceltaChi dati={dati} tipi={["regno", "npc", "pg", "creatura"]} value={signore} onChange={setSignore} label="Signore" disabled={busy} escludi={vassallo} /></label>
      <label className="field ab-largo"><span className="label">Nota</span>
        <input className="input" value={nota} maxLength={500} disabled={busy} onChange={(e) => setNota(e.target.value)} /></label>
      <p className="hint ab-largo">Un signore alla volta e niente cicli. Il contratto (che cosa, quanto, ogni quanto) si aggiunge dopo, aprendo il vassallaggio.</p>
      <div className="row ab-largo"><span className="spacer" /><button className="btn primary" type="submit" disabled={busy || !a || !b}>Stipula</button></div>
    </form>
  );
}
