/* Che cosa sa fare chi lavora (D644, D666, D670): i progetti che conosce, come preset o come ricetta, e i pezzi che sa già
   mettere senza tirare, e che cosa portano i materiali con cui è riuscito (D705). Con la ricetta si preme un bottone; con il preset, o senza essere del mestiere, si lavora a mano.
   Il Master insegna e toglie; il giocatore propone un progetto suo, o chiede la ricetta di uno che gli è riuscito (D645). Che cosa si può fare, e perché no, lo dice il server. */
import { useCallback, useEffect, useState } from "react";
import { errorText } from "../../api/client";
import { lavoroApi, type LavoroEsito, type SaFare as Sapere, type SezPezzi } from "../../api/lavoro";
import { oggettiApi } from "../../api/oggetti";
import { conferma } from "../../lib/conferma";
import { mancano, nomeCome, tempoRicetta, testoMaestria } from "../../lib/lavoro";
import type { RifPortatore } from "../../lib/portatori";
import { romano } from "../../lib/vocabolari";
import { altezza } from "../catalogo/Comuni";
import { Finestra } from "../oggetti/GestioneOggetti";
import { SceltaRicerca } from "../SceltaRicerca";
import { InlineError } from "../Status";
import { useToast } from "../Toast";
import { ApriLavoro } from "./ApriLavoro";
import { FaiVersione } from "./FaiVersione";
import { Luogo } from "./Luogo";
import { ChiediRicetta, ProponiProgetto, useScelteProposta } from "./Proposta";
import { Togli, opzioni } from "./Righe";
import { Stima } from "./Stima";

type Progetto = Sapere["progetti"][number];

export function SaFare({ chi, master, versione, onAperto }: { chi: RifPortatore; master: boolean; versione: number; onAperto: (id: number) => void }) {
  const toast = useToast();
  const { tipo, id } = chi;
  const [s, setS] = useState<Sapere | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [copia, setCopia] = useState<{ p: Progetto; bottone: boolean } | null>(null);
  const [versioneDi, setVersioneDi] = useState<Progetto | null>(null);
  const [luogo, setLuogo] = useState<number | null>(null);
  const [insegna, setInsegna] = useState(false);
  const [proponi, setProponi] = useState(false);
  const [ricetta, setRicetta] = useState<Progetto | null>(null);
  const [scelte, rileggiScelte] = useScelteProposta(!master && tipo === "pg" ? id : null, versione);
  const leggi = useCallback(() => lavoroApi.saFare({ tipo, id }, luogo).then(setS).catch((e) => setErr(errorText(e))), [tipo, id, luogo]);
  useEffect(() => { void leggi(); }, [leggi, versione]);
  if (!s) return <InlineError message={err} />;
  const fatto = (r: LavoroEsito) => {
    toast("LAVORO", [r.lavoro.bottone ? `Fatto: «${r.lavoro.opera_nome}»${r.lavoro.quanti > 1 ? ` × ${r.lavoro.quanti}` : ""}.` : `«${r.lavoro.nome}» è sul banco.`, ...r.note]);
    onAperto(r.lavoro.id);
  };
  const dove = (p: Progetto) => s.luoghi.filter((x) => p.base_id != null && x.produce.includes(p.base_id));
  async function vai(p: Progetto, bottone: boolean) {
    if (p.rielabora || (p.raccoglie && !dove(p).some((x) => x.id === luogo)) || (bottone && p.materiali.some((m) => m.opere.length > 0))) { setCopia({ p, bottone }); return; }
    if (bottone && !(await conferma(`Fare «${p.nome}» con la ricetta? Ci vogliono ${tempoRicetta(p.secondi ?? 0)}${p.raccoglie ? "" : " e i materiali escono subito"}.`))) return;
    setBusy(true); setErr(null);
    try { fatto(await lavoroApi.apri({ portatore: chi, progetto_id: p.id, possedimento_id: luogo, bottone })); } catch (e) { setErr(errorText(e)); } finally { setBusy(false); }
  }
  async function togli(kid: number, nome: string) {
    if (!(await conferma(`Togliere «${nome}» da ciò che sa fare?`))) return;
    try { await lavoroApi.dimentica(kid); await leggi(); } catch (e) { setErr(errorText(e)); }
  }
  const vuoto = !s.progetti.length && !s.pezzi.length && !s.materiali.length && !s.basi.length;
  if (vuoto && !master && !scelte) return null;
  return (
    <section className="stack" aria-label="Che cosa sa fare">
      <span className="label">Che cosa sa fare</span>
      {vuoto && <p className="small muted">{master ? "Ancora niente: insegna una ricetta, oppure si impara lavorando." : "Ancora niente: proponi un progetto al Master, oppure si impara lavorando."}</p>}
      {s.progetti.length > 0 && <Luogo luoghi={s.luoghi} value={luogo} onChange={setLuogo} disabled={busy} />}
      {s.progetti.length > 0 && (
        <div className="lv-sa scroll-y" style={altezza("260px")}>
          {s.progetti.map((p) => {
            const manca = mancano(p);
            const senza = p.manca ?? p.senza_bottone;
            // D716: su che cosa, e dove
            const niente = p.rielabora && !p.copie.length ? `Niente da lavorare: non ha ${p.categoria ? `un oggetto di «${p.categoria}»` : "un oggetto"} a cui serve` : p.raccoglie && !dove(p).length ? "Non conosce un luogo dove si trova" : "";
            return (
              <div key={p.conoscenza_id} className="lv-riga-sa">
                <div className="lv-testa">
                  <b title={[p.descrizione, `Pezzi: ${p.pezzi.join(", ")}`, p.versione ? `Versione: ${p.versione}` : "", p.da ? `Insegnato da ${p.da}` : ""].filter(Boolean).join("\n")}>{p.nome}</b>
                  <span className={`chip ${p.come === "ricetta" ? "gold" : "muted"}`}>{nomeCome(p.come)}</span>
                  <span className="small muted" title={p.materiali.map((m) => `${m.nome} ${m.ha}/${m.quantita}`).join("\n") || undefined}>
                    {[p.raccoglie ? "si raccoglie" : p.smonta ? "smonta" : "", p.quanti > 1 && !p.raccoglie ? `ne escono ${p.quanti}` : "", p.secondi != null && !senza ? tempoRicetta(p.secondi) : ""].filter(Boolean).join(" · ")}</span>
                </div>
                <Stima s={p.stima} />
                {senza && <span className="hint warn">{p.manca ? `Non ancora: ${p.manca}` : `Ricetta: ${p.senza_bottone}`}</span>}
                {!senza && niente && <span className="hint">{niente}.</span>}
                <div className="lv-comandi">
                  <span className="spacer" />
                  {p.come === "ricetta" && (!senza || master) && <button type="button" className={`btn ${senza ? "" : "primary"}`} disabled={busy || manca.length > 0 || !!niente} title={manca.length ? `Mancano: ${manca.join(", ")}` : senza ? "Un'eccezione del Master" : undefined} onClick={() => vai(p, true)}>Usa la ricetta</button>}
                  {p.come === "ricetta" && !p.manca && <button type="button" className="btn" disabled={busy || !!niente} title="Migliori una cosa e ne peggiori un'altra. Se riesce la ricetta nuova è tua, e questa resta" onClick={() => setVersioneDi(p)}>Fanne una versione</button>}
                  {scelte?.ricette.includes(p.id) && <button type="button" className="btn" disabled={busy} title="Ti è riuscito a mano: puoi chiedere al Master di farne una ricetta" onClick={() => setRicetta(p)}>Chiedi la ricetta</button>}
                  <button type="button" className="btn" disabled={busy || !!niente || (!!p.manca && !master)} onClick={() => vai(p, false)}>Lavora a mano</button>
                  {master && <Togli che={p.nome} onClick={() => togli(p.conoscenza_id, p.nome)} />}
                </div>
              </div>
            );
          })}
        </div>
      )}
      {s.pezzi.length > 0 && (
        <div className="lv-passaggi scroll-y" style={altezza("120px")}>
          {s.pezzi.map((p) => (
            <span key={p.conoscenza_id} className={`chip ${p.pronto ? "good" : "muted"}`}
                  title={[p.abilita, ...p.effetti, testoMaestria(p), p.pronto ? "Lo mette in ogni opera senza tirare" : "Lo conosce, ma non è ancora del mestiere: lo lavora a mano", p.da ? `Insegnato da ${p.da}` : "", p.risolto ? `Riuscito a mano in un'opera che puntava a ${p.risolto}` : ""].filter(Boolean).join("\n")}>
              {p.nome} {romano(p.maestria)}{master && <button type="button" className="lv-togli" aria-label={`Togli ${p.nome}`} onClick={() => togli(p.conoscenza_id, p.nome)}>✕</button>}
            </span>
          ))}
        </div>
      )}
      {s.basi.length > 0 && <>
        <span className="label" title="Si imparano smontando un oggetto: ci si fa partire un progetto nuovo">Basi che conosce</span>
        <div className="scroll-y" style={altezza("120px")}>
          {s.basi.map((b) => (
            <div key={b.conoscenza_id} className="small"><b>{b.nome}</b> <span className="muted">{[b.rarita && !b.nome.endsWith(b.rarita) ? b.rarita : "", ...b.numeri].filter(Boolean).join(" · ")}</span>
              {b.manca && <span className="hint warn"> Non ancora: {b.manca}</span>}
              {master && <button type="button" className="lv-togli" aria-label={`Togli ${b.nome}`} onClick={() => togli(b.conoscenza_id, b.nome)}>✕</button>}</div>
          ))}
        </div>
      </>}
      {s.materiali.length > 0 && <>
        <span className="label" title="Si impara riuscendoci: vale per ogni unità usata">Materiali che conosce</span>
        <div className="scroll-y" style={altezza("120px")}>
          {s.materiali.map((m) => (
            <div key={m.conoscenza_id} className="small" title={m.da ? `Glielo ha detto ${m.da}` : undefined}><b>{m.nome}</b> <span className="muted">{m.righe.join(" · ")}</span>
              {master && <button type="button" className="lv-togli" aria-label={`Togli ${m.nome}`} onClick={() => togli(m.conoscenza_id, m.nome)}>✕</button>}</div>
          ))}
        </div>
      </>}
      {master && <div className="row"><button type="button" className="btn" onClick={() => setInsegna(true)}>Insegna</button></div>}
      {scelte && <div className="row"><button type="button" className="btn" onClick={() => setProponi(true)}>Proponi un progetto</button></div>}
      <InlineError message={err} />
      {proponi && scelte && <ProponiProgetto pg={id} scelte={scelte} chiudi={() => setProponi(false)} fatto={() => setProponi(false)} />}
      {ricetta && <ChiediRicetta pg={id} progetto={ricetta} chiudi={() => setRicetta(null)} fatto={() => { setRicetta(null); rileggiScelte(); }} />}
      {copia && <ApriLavoro chi={chi} progetti={[copia.p]} fisso={copia.p.id} bottone={copia.bottone} materiali={copia.bottone ? copia.p.materiali : []} copie={copia.p.copie} cerca={copia.p.raccoglie ? copia.p.base_id : null} luogo={luogo} smonta={copia.p.smonta} chiudi={() => setCopia(null)} onAperto={onAperto} />}
      {versioneDi && <FaiVersione chi={chi} p={versioneDi} luogo={luogo} chiudi={() => setVersioneDi(null)} onAperto={onAperto} />}
      {insegna && <Insegna chi={chi} chiudi={() => setInsegna(false)} fatto={() => void leggi()} />}
    </section>
  );
}

function Insegna({ chi, chiudi, fatto }: { chi: RifPortatore; chiudi: () => void; fatto: () => void }) {
  const [cat, setCat] = useState<SezPezzi | null>(null);
  const [oggetti, setOggetti] = useState<{ id: number; nome: string; archiviato: boolean }[]>([]);
  const [che, setChe] = useState("ricetta");
  const [quale, setQuale] = useState("");
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let vivo = true;
    lavoroApi.sezione().then((r) => { if (vivo) setCat(r); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    oggettiApi.sezione().then((r) => { if (vivo) setOggetti(r.oggetti.map((o) => ({ id: o.id, nome: o.nome, archiviato: o.archiviata }))); }).catch((e) => { if (vivo) setErr(errorText(e)); });
    return () => { vivo = false; };
  }, []);
  const scelte = (che === "materiale" ? oggetti : (che === "pezzo" ? cat?.pezzi : cat?.progetti) ?? []).filter((x) => !x.archiviato);
  async function ok() {
    setBusy(true); setErr(null);
    try {
      await lavoroApi.insegna(che === "pezzo" ? { portatore: chi, pezzo_id: Number(quale) } : che === "materiale" ? { portatore: chi, materiale_id: Number(quale) } : { portatore: chi, progetto_id: Number(quale), come: che });
      fatto();
      chiudi();
    } catch (e) { setErr(errorText(e)); setBusy(false); }
  }
  return (
    <Finestra titolo="Insegna" chiudi={chiudi} piede={<>
      <button type="button" className="btn" onClick={chiudi}>Annulla</button>
      <button type="button" className="btn primary" disabled={busy || !quale} onClick={ok}>Insegna</button>
    </>}>
      <div className="field"><label className="label" htmlFor="lv-che">Che cosa</label>
        <select className="input" id="lv-che" value={che} onChange={(e) => { setChe(e.target.value); setQuale(""); }}>
          <option value="ricetta">Una ricetta: la rifà con un bottone</option>
          <option value="preset">Un preset: lo lavora a mano</option>
          <option value="pezzo">Un pezzo solo</option>
          <option value="materiale">Che cosa porta un materiale</option>
        </select></div>
      <div className="field"><span className="label">Quale</span>
        <SceltaRicerca label="Quale" opzioni={opzioni(scelte)} value={quale} placeholder="Scegli…" onChange={setQuale} /></div>
      {cat && che !== "materiale" && scelte.length === 0 && <p className="small muted">Nel catalogo non c'è ancora niente: si scrive in Catalogo → Pezzi e Progetti.</p>}
      <InlineError message={err} />
    </Finestra>
  );
}
