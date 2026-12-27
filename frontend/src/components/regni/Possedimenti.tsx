/* I possedimenti (D293, D295, D296, D304, D307, D316) e il dominio di un titolare (D292, D294). Un possedimento lo
   tiene un PG, un PNG o un regno; il titolare cambia solo con un passaggio di mano, che resta nella storia con il
   motivo; la posizione (un piano, x, y) cambia nel tempo, un'orda o una nave si muovono. `?tit=regno:3` sceglie il
   titolare, `&p=<id>` apre un possedimento. */
import { useEffect, useMemo, useState } from "react";
import { errorText } from "../../api/client";
import { regniApi, type Dominio, type Possedimento, type TipoTitolare } from "../../api/regni";
import { chiConTipo, numero, quando, testoModificatore } from "../../lib/regniMaster";
import { InlineError, Loading } from "../Status";
import { Win } from "../Win";
import { Campo, altezza } from "../catalogo/Comuni";
import BarraSalva, { diverso } from "../BarraSalva";
import { BarraBlocco, Casella, CasellaTutti, useScelta } from "../SceltaMultipla";
import { Riga, SceltaChi, SceltaId, Storia, chiDa, chiaveChi, pezziDi, useAzione, type Dati } from "./Comuni";
import { ChiLoConosce } from "./ChiLoConosce";
import { Distanze } from "./Distanze";
import { VociMercato, erroreVoci, vociCorpo, vociDaRighe, type VoceMCorpo } from "./VociMercato";
import { ConcessioniFonte } from "../ConcessioniFonte";
import { conferma } from "../../lib/conferma";

export function PossedimentiVista({ dati, tit, pid, onTit, onApri, onPezzi }: {
  dati: Dati; tit: string; pid: number | "nuovo" | null; onTit: (k: string) => void; onApri: (p: number | "nuovo" | null) => void;
  /** A: un pezzo creato al volo da un menu (un tipo di possedimento, una misura): chi chiama rilegge i pezzi */
  onPezzi?: () => void;
}) {
  const [tutti, setTutti] = useState<Possedimento[] | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const [dominio, setDominio] = useState<Dominio | null>(null);
  const [nonce, setNonce] = useState(0);
  const titolare = chiDa(tit);
  useEffect(() => {
    regniApi.possedimenti().then((x) => { setTutti(x); setErr(null); }).catch((e) => setErr(errorText(e)));
  }, [nonce]);
  useEffect(() => {
    setDominio(null);
    if (titolare) regniApi.dominio(titolare.tipo as TipoTitolare, titolare.id).then(setDominio).catch((e) => setErr(errorText(e)));
  }, [tit, nonce]); // eslint-disable-line react-hooks/exhaustive-deps
  const visibili = useMemo(() => (tutti ?? []).filter((p) => !tit || chiaveChi(p.titolare) === tit), [tutti, tit]);
  const ricarica = () => setNonce((x) => x + 1);
  const s = useScelta();
  const { busy, run, toast } = useAzione();
  const inBlocco = async (ids: number[], campi: Record<string, unknown>) => {
    const esito = await run(() => regniApi.possedimentiInBlocco(ids, campi));
    if (esito) { toast("REGNI", [`${esito.testo}.`]); ricarica(); }
    return !!esito;
  };

  return (
    <div className="ab-pagina mi-pagina">
      <div className="ab-lato">
        <Win title="Possedimenti" className="ab-elenco" right={<button type="button" className="btn primary" onClick={() => onApri("nuovo")}>Nuovo possedimento</button>}>
          <div className="ab-filtri">
            <SceltaChi dati={dati} tipi={["regno", "pg", "npc", "creatura"]} value={tit} onChange={onTit} vuota="Tutti i titolari" label="Titolare" />
          </div>
          <InlineError message={err} />
          {visibili.length > 0 && <CasellaTutti s={s} ids={visibili.map((p) => p.id)} />}
          {!tutti ? (!err && <Loading />) : visibili.length === 0 ? <p className="small muted">{tit ? "Questo titolare non tiene possedimenti." : "Nessun possedimento."}</p> : (
            <ul className="ab-righe scroll-y" style={altezza("min(56vh, 540px)")}>
              {visibili.map((p) => (
                <li key={p.id} className="sm-li">
                  <Casella s={s} id={p.id} nome={p.nome} />
                  <button type="button" className={`ab-riga${p.id === pid ? " attiva" : ""}`} aria-pressed={p.id === pid} onClick={() => onApri(p.id)}
                    title={[p.descrizione, `Tipo: ${p.tipo.nome}`, `Titolare: ${chiConTipo(p.titolare, "nessuno (terra di nessuno)")}`,
                      p.amministratore ? `Amministra: ${chiConTipo(p.amministratore)}` : "", p.contenitore ? `Dentro: ${p.contenitore.nome}` : "",
                      p.posizione ? `Posizione: ${p.posizione.piano?.nome ?? "?"} (${p.posizione.x}, ${p.posizione.y})` : "",
                      ...p.misure.map((m) => `${m.nome}: ${m.valore}`)].filter(Boolean).join("\n")}>
                    <span className="ab-nome">{p.nome}</span>
                    <span className="ab-sotto small muted">{p.tipo.nome} · {p.titolare?.nome ?? "nessuno"}</span>
                    {p.capitale && <span className="chip gold">capitale</span>}
                    {p.terra_di_nessuno && <span className="chip warn" title="Senza governo, si conquista con un passaggio di mano">terra di nessuno</span>}
                  </button>
                </li>
              ))}
            </ul>
          )}
          <BarraBlocco s={s} busy={busy} onApplica={inBlocco} campi={[
            { chiave: "tipo_id", etichetta: "tipo", valori: pezziDi(dati, "tipo_possedimento", null).map((o) => ({ valore: String(o.id), etichetta: o.nome, corpo: o.id })) },
            { chiave: "contenitore_id", etichetta: "dentro", valori: [{ valore: "0", etichetta: "Nessun contenitore", corpo: null },
              ...(tutti ?? []).map((x) => ({ valore: String(x.id), etichetta: x.nome, corpo: x.id }))] },
          ]} />
          <p className="hint">{visibili.length} possedimenti · passa sopra a una riga per il dettaglio.</p>
        </Win>
        {titolare && (
          <Win title={`Dominio · ${dominio?.titolare.nome ?? "…"}`} className="mi-sez" right={<span className="chip muted" title="I suoi possedimenti e quelli dei suoi vassalli, più i modificatori dei suoi pezzi">emergente</span>}>
            {dominio ? <DominioVista d={dominio} /> : <Loading />}
          </Win>
        )}
      </div>
      <div className="ab-lato">
        {pid === "nuovo"
          ? <Win title="Nuovo possedimento" right={<button type="button" className="btn ghost icon" aria-label="Chiudi" title="Chiudi" onClick={() => onApri(null)}>✕</button>}>
              <NuovoPossedimento dati={dati} tutti={tutti ?? []} tit={tit} onCreato={(x) => { ricarica(); onApri(x.id); }} onPezzi={onPezzi} />
            </Win>
          : pid != null
            ? <SchedaPossedimento key={pid} pid={pid} dati={dati} tutti={tutti ?? []} onCambiato={ricarica} onEliminato={() => { ricarica(); onApri(null); }} chiudi={() => onApri(null)} />
            : (
              <Win title="Scheda del possedimento">
                <p className="small muted">Scegli un possedimento, o creane uno nuovo.</p>
                <p className="hint">Città, castello, miniera, porto, una nave, un'orda: lo tiene un PG, un PNG o un regno, può stare dentro un altro e può avere un amministratore. I suoi numeri fanno il dominio di chi lo tiene.</p>
              </Win>
            )}
      </div>
    </div>
  );
}

/* ---------------- la scheda ---------------- */
function SchedaPossedimento({ pid, dati, tutti, onCambiato, onEliminato, chiudi }: {
  pid: number; dati: Dati; tutti: Possedimento[]; onCambiato: () => void; onEliminato: () => void; chiudi: () => void;
}) {
  const [p, setP] = useState<Possedimento | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const { busy, run, toast } = useAzione();
  useEffect(() => { regniApi.possedimento(pid).then(setP).catch((e) => setErr(errorText(e))); }, [pid]);
  const aggiorna = async (fn: () => Promise<Possedimento & { note?: string[] }>, fatto: string) => {
    const x = await run(fn);
    if (x) { setP(x); onCambiato(); toast("REGNI", [fatto, ...(x.note ?? [])], { gold: !!x.note?.length }); }
    return !!x;
  };
  const chiudiBtn = <button type="button" className="btn ghost icon" aria-label="Chiudi la scheda" title="Chiudi" onClick={chiudi}>✕</button>;
  if (!p) return <Win title="Possedimento" right={chiudiBtn}>{err ? <InlineError message={err} /> : <Loading />}</Win>;
  return (
    <>
      <Win title={`Possedimento · ${p.nome}`} right={<>{p.terra_di_nessuno && <span className="chip warn">terra di nessuno</span>}{chiudiBtn}</>}>
        <PossedimentoForm key={`f${p.id}-${p.misure.map((m) => `${m.misura_id}:${m.valore}`).join()}`} p={p} dati={dati} tutti={tutti} busy={busy}
          onSalva={(b) => aggiorna(() => regniApi.modificaPossedimento(p.id, b), `«${p.nome}» salvato.`)} />
      </Win>
      <Win title="Passaggio di mano" className="mi-sez" right={<span className="chip muted" title="Resta nella storia, con il motivo">tiene: {p.titolare?.nome ?? "nessuno"}</span>}>
        <Passaggio key={`t${chiaveChi(p.titolare)}`} p={p} dati={dati} busy={busy}
          onPassa={(k, motivo) => aggiorna(() => regniApi.passaggio(p.id, chiDa(k), motivo), k ? "Passato di mano." : "Ora è terra di nessuno.")} />
      </Win>
      <Win title="Posizione" className="mi-sez" right={<span className="chip muted" title="Un'orda, una nave si muovono; ogni spostamento resta">cambia nel tempo</span>}>
        <PosizioneBox key={`p${p.posizione?.da_ora ?? "n"}`} p={p} dati={dati} busy={busy} onSposta={(b) => aggiorna(() => regniApi.posizione(p.id, b), "Spostato.")} />
      </Win>
      <Win title="Che cosa produce e che cosa cerca" className="mi-sez" right={<span className="chip muted" title="Vale per il prezzo e per ciò che ci si raccoglie, qui e nei luoghi che contiene. Senza voci vale ciò che dice il suo regno">{p.mercato?.length ? "al posto del regno" : "come il suo regno"}</span>}>
        <MercatoDelLuogo key={`m${JSON.stringify(p.mercato)}`} p={p} dati={dati} busy={busy} onSalva={(voci) => aggiorna(() => regniApi.mercatoDelLuogo(p.id, voci), "Mercato del luogo salvato.")} />
      </Win>
      {(p.contiene ?? []).length > 0 && (
        <Win title="Contiene" className="mi-sez">
          <ul className="rg-righe scroll-y">{(p.contiene ?? []).map((x) => <Riga key={x.id} titolo={x.nome} dettaglio={x.nome} />)}</ul>
        </Win>
      )}
      {(p.abitanti ?? []).length > 0 && (
        <Win title="Ci vivono" className="mi-sez" right={<span className="chip muted" title="I PNG che hanno qui il loro luogo (si sceglie nell'archivio dei PNG)">{(p.abitanti ?? []).length}</span>}>
          <ul className="rg-righe scroll-y">{(p.abitanti ?? []).map((x) => <Riga key={x.id} titolo={x.nome} sotto={x.ruolo} dettaglio={`${x.nome} · ${x.ruolo}`} />)}</ul>
        </Win>
      )}
      <Win title="Chi lo conosce" className="mi-sez" right={<span className="chip muted" title="D595: ognuno sa ciò che ne ha visto o gli hanno raccontato">per personaggio</span>}>
        <ChiLoConosce luogo={p} dati={dati} />
      </Win>
      <Distanze p={p} tutti={tutti} />
      <Win title="Concessioni" className="mi-sez" right={<span className="chip muted" title="D515: a chi ci vive o a chi ci si trova (lo dice ogni concessione); anche il tipo di possedimento concede, nel catalogo dei regni">luogo</span>}>
        <ConcessioniFonte fonte={{ tipo: "possedimento", id: p.id }} titolo="Ciò che dà a chi ci vive o ci si trova" />
      </Win>
      <Win title="Storia" className="mi-sez"><Storia eventi={p.storia ?? []} vuoto="Nessun passaggio di mano." /></Win>
      <div className="row">
        <span className="spacer" />
        <button type="button" className="btn danger" disabled={busy} title="Per un errore: un possedimento conquistato passa di mano, non si elimina"
          onClick={async () => {
            if (!await conferma(`Eliminare «${p.nome}»? Per una conquista usa il passaggio di mano.`)) return;
            const ok = await run(async () => { await regniApi.eliminaPossedimento(p.id); return true; });
            if (ok) { toast("REGNI", [`«${p.nome}» eliminato.`]); onEliminato(); }
          }}>Elimina il possedimento</button>
      </div>
    </>
  );
}

/** D724: le righe di un luogo solo (una miniera), al posto di quelle del suo regno. */
function MercatoDelLuogo({ p, dati, busy, onSalva }: { p: Possedimento; dati: Dati; busy: boolean; onSalva: (voci: VoceMCorpo[]) => Promise<boolean> }) {
  const [voci, setVoci] = useState(() => vociDaRighe(p.mercato ?? []));
  const errore = erroreVoci(voci);
  return (
    <>
      <VociMercato voci={voci} setVoci={setVoci} dati={dati} busy={busy} vuoto="Vale ciò che dice il suo regno." />
      <div className="row">
        <span className="spacer" />
        {errore && <span className="hint bad" role="alert">{errore}</span>}
        <button type="button" className="btn primary rg-mini" disabled={busy || !!errore} onClick={() => void onSalva(vociCorpo(voci))}>Salva</button>
      </div>
    </>
  );
}

type Corpo = Parameters<typeof regniApi.modificaPossedimento>[1];
interface RigaMisura { id: number | null; valore: string }
function PossedimentoForm({ p, dati, tutti, busy, onSalva }: { p: Possedimento; dati: Dati; tutti: Possedimento[]; busy: boolean; onSalva: (b: Corpo) => Promise<boolean> }) {
  const [nome, setNome] = useState(p.nome);
  const [tipo, setTipo] = useState<number | null>(p.tipo.id);
  const [descrizione, setDescrizione] = useState(p.descrizione);
  const [contenitore, setContenitore] = useState<number | null>(p.contenitore?.id ?? null);
  const [amm, setAmm] = useState(chiaveChi(p.amministratore));
  const [capitale, setCapitale] = useState(p.capitale);
  const [partenza, setPartenza] = useState(p.partenza);
  const [portata, setPortata] = useState(p.portata_propria != null ? String(p.portata_propria) : "");
  const [misure, setMisure] = useState<RigaMisura[]>(p.misure.map((m) => ({ id: m.misura_id, valore: String(m.valore) })));
  const pt = numero(portata);
  const errM = misure.findIndex((m) => m.id == null || numero(m.valore) == null || numero(m.valore) === undefined);
  const errore = !nome.trim() ? "Dai un nome." : tipo == null ? "Scegli il tipo." : pt === undefined || (pt != null && pt < 0) ? "La portata è un numero non negativo, o vuota."
    : errM >= 0 ? `Misura ${errM + 1}: scegli la misura e scrivi un numero.` : new Set(misure.map((m) => m.id)).size < misure.length ? "Una misura compare due volte." : "";
  const sporco = diverso([nome, tipo, descrizione, contenitore, amm, capitale, partenza, portata, misure],
    [p.nome, p.tipo.id, p.descrizione, p.contenitore?.id ?? null, chiaveChi(p.amministratore), p.capitale, p.partenza,
      p.portata_propria != null ? String(p.portata_propria) : "", p.misure.map((m) => ({ id: m.misura_id, valore: String(m.valore) }))]);
  const cm = (i: number, x: Partial<RigaMisura>) => setMisure((xs) => xs.map((m, j) => (j === i ? { ...m, ...x } : m)));
  function salva() {
    const mis: Record<number, number | null> = {};
    for (const m of p.misure) mis[m.misura_id] = null;
    for (const m of misure) mis[m.id as number] = numero(m.valore) as number;
    onSalva({ nome: nome.trim(), tipo_id: tipo as number, descrizione: descrizione.trim(), contenitore_id: contenitore, amministratore: chiDa(amm),
      capitale, partenza, portata: pt ?? null, misure: mis });
  }
  return (
    <form className="mi-def" onSubmit={(e) => { e.preventDefault(); if (!errore) salva(); }}>
      <Campo label="Nome"><input className="input" value={nome} maxLength={120} onChange={(e) => setNome(e.target.value)} /></Campo>
      <Campo label="Tipo"><SceltaId opzioni={pezziDi(dati, "tipo_possedimento", tipo)} value={tipo} onChange={setTipo} label="Tipo di possedimento" ricerca /></Campo>
      <Campo label="Descrizione" largo><textarea className="input" rows={2} value={descrizione} onChange={(e) => setDescrizione(e.target.value)} /></Campo>
      <Campo label="Dentro" title="Il quartiere nella città, la città nella provincia">
        <SceltaId opzioni={tutti.filter((x) => x.id !== p.id).map((x) => ({ id: x.id, nome: x.nome }))} value={contenitore} onChange={setContenitore} vuota="Nessun contenitore" label="Contenitore" />
      </Campo>
      <Campo label="Amministratore" title="Il re tiene la città, il governatore la amministra">
        <SceltaChi dati={dati} tipi={["npc", "pg", "creatura", "seggio"]} value={amm} onChange={setAmm} vuota="Nessuno" label="Amministratore" />
      </Campo>
      <Campo label="Portata" title={`Vuota = quella del tipo${p.portata_propria == null && p.portata != null ? ` (${p.portata})` : ""}`}>
        <input className="input num" inputMode="decimal" value={portata} placeholder={p.portata_propria == null && p.portata != null ? String(p.portata) : "del tipo"} onChange={(e) => setPortata(e.target.value)} />
      </Campo>
      <label className="mi-check small" title="La capitale del titolare; passando di mano resta a chi la teneva">
        <input type="checkbox" checked={capitale} onChange={(e) => setCapitale(e.target.checked)} /> capitale
      </label>
      <label className="mi-check small" title="Chi crea un personaggio può scegliere questo luogo invece di un regno: nasce senza cittadinanza">
        <input type="checkbox" checked={partenza} onChange={(e) => setPartenza(e.target.checked)} /> si può partire da qui
      </label>
      <div className="mi-blocco ab-largo">
        <span className="label" title="I numeri del possedimento (misure del catalogo): da qui emergono le statistiche del dominio">Numeri</span>
        {misure.length === 0 && <p className="small muted">Nessun numero.</p>}
        {misure.map((m, i) => (
          <div key={i} className="rg-riga-mod">
            <SceltaId opzioni={pezziDi(dati, "misura", m.id)} value={m.id} onChange={(id) => cm(i, { id })} label="Misura" />
            <input className="input num rg-num" inputMode="decimal" aria-label="Valore" value={m.valore} onChange={(e) => cm(i, { valore: e.target.value })} />
            <button type="button" className="btn ghost icon" aria-label="Togli" title="Togli" onClick={() => setMisure((xs) => xs.filter((_, j) => j !== i))}>✕</button>
          </div>
        ))}
        <div><button type="button" className="btn ghost rg-mini" onClick={() => setMisure((xs) => [...xs, { id: null, valore: "" }])}>+ Numero</button></div>
      </div>
      <BarraSalva sporco={sporco} className="ab-largo">
        <span className="spacer" />
        {errore && <span className="hint bad" role="alert">{errore}</span>}
        <button className="btn primary" type="submit" disabled={busy || !!errore}>Salva</button>
      </BarraSalva>
    </form>
  );
}

function Passaggio({ p, dati, busy, onPassa }: { p: Possedimento; dati: Dati; busy: boolean; onPassa: (k: string, motivo: string) => Promise<boolean> }) {
  const [chi, setChi] = useState(chiaveChi(p.titolare));
  const [motivo, setMotivo] = useState("");
  const uguale = chi === chiaveChi(p.titolare);
  return (
    <div className="mi-veloce">
      <SceltaChi dati={dati} tipi={["regno", "pg", "npc", "creatura"]} value={chi} onChange={setChi} vuota="Nessuno (terra di nessuno)" label="Nuovo titolare" disabled={busy} />
      <input className="input" placeholder="motivo (conquista, eredità, dote…)" aria-label="Motivo" maxLength={500} value={motivo} disabled={busy} onChange={(e) => setMotivo(e.target.value)} />
      <button type="button" className="btn primary rg-mini" disabled={busy || uguale} title={uguale ? "Scegli un titolare diverso" : "Adesso sull'orologio, con la storia"}
        onClick={async () => { if (await onPassa(chi, motivo.trim())) setMotivo(""); }}>Passa di mano</button>
    </div>
  );
}

function PosizioneBox({ p, dati, busy, onSposta }: { p: Possedimento; dati: Dati; busy: boolean; onSposta: (b: { piano_id: number; x: number; y: number }) => Promise<boolean> }) {
  const [piano, setPiano] = useState<number | null>(p.posizione?.piano?.id ?? null);
  const [x, setX] = useState(p.posizione ? String(p.posizione.x) : "");
  const [y, setY] = useState(p.posizione ? String(p.posizione.y) : "");
  const nx = numero(x), ny = numero(y);
  const ok = piano != null && nx != null && nx !== undefined && ny != null && ny !== undefined;
  const storia = [...(p.posizioni ?? [])].reverse();
  return (
    <>
      <p className="small">{p.posizione ? `Adesso: ${p.posizione.piano?.nome ?? "?"} (${p.posizione.x}, ${p.posizione.y}) dal ${quando(p.posizione.da_ora)}` : "Nessuna posizione: la mappa è un contratto, il dato c'è già."}</p>
      <div className="mi-veloce">
        <SceltaId opzioni={pezziDi(dati, "piano", piano)} value={piano} onChange={setPiano} label="Piano" disabled={busy} />
        <input className="input num rg-num" inputMode="decimal" aria-label="x" placeholder="x" value={x} disabled={busy} onChange={(e) => setX(e.target.value)} />
        <input className="input num rg-num" inputMode="decimal" aria-label="y" placeholder="y" value={y} disabled={busy} onChange={(e) => setY(e.target.value)} />
        <button type="button" className="btn primary rg-mini" disabled={busy || !ok} onClick={() => onSposta({ piano_id: piano as number, x: nx as number, y: ny as number })}>Sposta</button>
      </div>
      {storia.length > 1 && (
        <ul className="rg-storia scroll-y">
          {storia.map((s, i) => (
            <li key={i} title={`${s.piano?.nome ?? "?"} (${s.x}, ${s.y})\ndal ${quando(s.da_ora)}${s.a_ora != null ? ` al ${quando(s.a_ora)}` : ""}`}>
              <span className="mono xs muted">{quando(s.da_ora)}</span><span className="small rg-taglia">{s.piano?.nome ?? "?"} ({s.x}, {s.y}){s.a_ora == null ? " · adesso" : ""}</span>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}

function NuovoPossedimento({ dati, tutti, tit, onCreato, onPezzi }: {
  dati: Dati; tutti: Possedimento[]; tit: string; onCreato: (p: Possedimento) => void; onPezzi?: () => void;
}) {
  const { busy, run, toast } = useAzione();
  const [nome, setNome] = useState("");
  const [tipo, setTipo] = useState<number | null>(null);
  const [titolare, setTitolare] = useState(tit);
  const [contenitore, setContenitore] = useState<number | null>(null);
  const [descrizione, setDescrizione] = useState("");
  return (
    <form className="mi-def" onSubmit={async (e) => {
      e.preventDefault();
      if (!nome.trim() || tipo == null) return;
      const x = await run(() => regniApi.creaPossedimento({ nome: nome.trim(), tipo_id: tipo, titolare: chiDa(titolare), contenitore_id: contenitore, descrizione: descrizione.trim() }));
      if (x) { toast("REGNI", [`«${x.nome}» creato.`], { gold: true }); onCreato(x); }
    }}>
      <Campo label="Nome"><input className="input" value={nome} maxLength={120} onChange={(e) => setNome(e.target.value)} /></Campo>
      <Campo label="Tipo"><SceltaId opzioni={pezziDi(dati, "tipo_possedimento")} value={tipo} onChange={setTipo} label="Tipo di possedimento"
        crea={{ cosa: "il tipo di possedimento", fai: async (n) => { const p = await regniApi.creaPezzo("tipo_possedimento", n); onPezzi?.(); return p.id; } }} /></Campo>
      <Campo label="Titolare"><SceltaChi dati={dati} tipi={["regno", "pg", "npc", "creatura"]} value={titolare} onChange={setTitolare} vuota="Nessuno (terra di nessuno)" label="Titolare" /></Campo>
      <Campo label="Dentro"><SceltaId opzioni={tutti.map((x) => ({ id: x.id, nome: x.nome }))} value={contenitore} onChange={setContenitore} vuota="Nessun contenitore" label="Contenitore" /></Campo>
      <Campo label="Descrizione" largo><textarea className="input" rows={2} value={descrizione} onChange={(e) => setDescrizione(e.target.value)} /></Campo>
      <p className="hint ab-largo">Numeri, amministratore, capitale, portata e posizione si danno nella scheda, dopo.</p>
      <div className="row ab-largo"><span className="spacer" /><button className="btn primary" type="submit" disabled={busy || !nome.trim() || tipo == null}>Crea</button></div>
    </form>
  );
}

/* ---------------- il dominio ---------------- */
/** Il dominio di un titolare (D292–D294): le statistiche (il dettaglio nel tooltip), le province, i vassalli. */
export function DominioVista({ d }: { d: Dominio }) {
  const { con_nome, emerse } = d.province;
  return (
    <div className="mi-blocco">
      {d.statistiche.length === 0 ? <p className="small muted">Nessuna statistica: i numeri vengono dai possedimenti.</p> : (
        <div className="mi-chips">
          {d.statistiche.map((s) => (
            <span key={s.misura_id} className="chip" title={`${s.nome}: base ${s.base}${s.modificatori.length ? `\n${s.modificatori.map((m) => `${testoModificatore(m)} (${m.fonte})`).join("\n")}` : ""}`}>
              {s.nome} <b>{s.valore}</b>
            </span>
          ))}
        </div>
      )}
      <p className="xs muted">
        {d.possedimenti.length} possedimenti propri{d.vassalli.length ? ` · ${d.vassalli.length} vassalli: ${d.vassalli.map((v) => v.titolare.nome).join(", ")}` : ""}
      </p>
      {(con_nome.length > 0 || emerse.length > 0) && (
        <div className="mi-chips">
          <span className="xs muted">Province:</span>
          {con_nome.map((p) => <span key={`n${p.id}`} className="chip gold" title={`${p.tipo} con un nome`}>{p.nome}</span>)}
          {emerse.map((p) => <span key={`e${p.tipo_id}`} className="chip violet" title={`Emersa: ${p.conta} ${p.da_tipo}, una ogni ${p.soglia}`}>{p.quante} {p.tipo}</span>)}
        </div>
      )}
    </div>
  );
}

