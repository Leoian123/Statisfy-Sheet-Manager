/* I seggi di un regno (D297, D300, D301, D322): chi siede, il mandato e la legge di successione, chi sceglie (seggi o
   gruppi), le facoltà (`estende_missioni`). La successione la propone il programma (elettori e candidati secondo la
   legge) e la decide il Master con «Insedia», anche usurpando: la storia lo registra. */
import { useState } from "react";
import { regniApi, type RegnoDettaglio, type Seggio, type Successione } from "../../api/regni";
import { chiave, durataBreve } from "../../lib/missioni";
import { chiConTipo, quando, testoDurata } from "../../lib/regniMaster";
import { Win } from "../Win";
import { Campo } from "../catalogo/Comuni";
import { RigheInBlocco } from "../RigheInBlocco";
import { DurataLunga, SceltaChi, SceltaId, Storia, chiDa, chiaveChi, pezziDi, tuttiSeggi, useAzione, vociDi, type Dati } from "./Comuni";
import { conferma } from "../../lib/conferma";

type Poi = <T>(fn: () => Promise<T>, fatto?: string) => Promise<T | undefined>;

export function Seggi({ r, dati, poi, busy }: { r: RegnoDettaglio; dati: Dati; poi: Poi; busy: boolean }) {
  const [aperto, setAperto] = useState<number | "nuovo" | "blocco" | null>(null);
  return (
    <Win title="Seggi e successione" className="mi-sez" right={<span className="row">
      <button type="button" className="btn ghost rg-mini" aria-expanded={aperto === "nuovo"} onClick={() => setAperto(aperto === "nuovo" ? null : "nuovo")}>+ Seggio</button>
      <button type="button" className="btn ghost rg-mini" aria-expanded={aperto === "blocco"} title="Più seggi insieme: uno per riga" onClick={() => setAperto(aperto === "blocco" ? null : "blocco")}>Più righe</button></span>}>
      {aperto === "blocco" && <RigheInBlocco label="Seggi, uno per riga" busy={busy} cosa="seggi" nomeQuanti={null} maxLen={120} placeholder={"Trono\nCancelliere\nMaresciallo"}
        aiuto="Un seggio per riga, nell'ordine in cui si elencano (dopo quelli che ci sono già). Titolo, legge, mandato e facoltà si scrivono dopo, con «Modifica il seggio»"
        chiudi={() => setAperto(null)}
        aggiungi={(() => {
          let i = 0;  // l'aggiungi resta quello del primo giro: `r` è il regno di prima, i conta le righe già passate
          return async (riga) => {
            const dopo = r.seggi.length ? Math.max(...r.seggi.map((s) => s.ordine)) + 1 : 0;
            const x = await poi(() => regniApi.creaSeggio(r.id, { nome: riga.testo, ordine: dopo + i }));
            if (!x) return false;
            i++;
            return true;
          };
        })()} />}
      {aperto === "nuovo" && <SeggioForm dati={dati} busy={busy} onAnnulla={() => setAperto(null)}
        onSalva={async (b) => { const x = await poi(() => regniApi.creaSeggio(r.id, { ...b, nome: b.nome ?? "" }), `Seggio «${b.nome}» creato.`); if (x) setAperto(x.id); return !!x; }} />}
      {r.seggi.length === 0 ? <p className="small muted">Nessun seggio: chi governa siede in un seggio, che è un titolo.</p> : (
        <ul className="rg-righe">
          {r.seggi.map((s) => (
            <li key={s.id} className={`rg-blocco${aperto === s.id ? " aperta" : ""}`}>
              <button type="button" className="rg-testa" aria-expanded={aperto === s.id} onClick={() => setAperto(aperto === s.id ? null : s.id)}
                title={[s.descrizione, `Mandato: ${testoDurata(s.mandato_s)}`, s.legge ? `Legge: ${s.legge.nome}` : "Nessuna legge di successione",
                  s.elettori.length ? `Scelgono: ${s.elettori.map((e) => e.nome).join(", ")}` : "Sceglie il Master",
                  s.titolo ? `Titolo: ${s.titolo.nome}` : "", s.facolta.length ? `Facoltà: ${s.facolta.join(", ")}` : ""].filter(Boolean).join("\n")}>
                <span className="rg-riga-t">{s.nome}</span>
                <span className="small rg-taglia">{s.occupante ? chiConTipo(s.occupante) : <span className="muted">vuoto</span>}</span>
                {s.secondi_rimasti != null && <span className={`chip ${s.secondi_rimasti > 0 ? "muted" : "bad"}`}>{s.secondi_rimasti > 0 ? `scade fra ${durataBreve(s.secondi_rimasti)}` : "mandato scaduto"}</span>}
                {s.facolta.includes("estende_missioni") && <span className="chip violet" title="Chi siede estende le missioni al regno">missioni</span>}
              </button>
              {aperto === s.id && <SeggioDentro key={s.id} s={s} r={r} dati={dati} poi={poi} busy={busy} />}
            </li>
          ))}
        </ul>
      )}
    </Win>
  );
}

function SeggioDentro({ s, r, dati, poi, busy }: { s: Seggio; r: RegnoDettaglio; dati: Dati; poi: Poi; busy: boolean }) {
  const { toast } = useAzione();
  const [modifica, setModifica] = useState(false);
  const note = (n: string[] | undefined, fatto: string) => toast("REGNI", [fatto, ...(n ?? [])]);
  return (
    <div className="mi-dentro">
      <p className="xs muted">
        {s.occupante ? `Siede ${chiConTipo(s.occupante)} dal ${quando(s.insediato_ora)}` : "Nessuno siede."}
        {` · mandato ${testoDurata(s.mandato_s)}`}{s.scade_ora != null ? ` (scade ${quando(s.scade_ora)})` : ""}
        {s.legge ? ` · legge «${s.legge.nome}»` : ""}{s.titolo ? ` · titolo «${s.titolo.nome}»` : ""}
      </p>
      <PropostaSuccessione s={s} dati={dati} busy={busy} onInsedia={async (occ, motivo) => {
        const x = await poi(() => regniApi.insedia(s.id, occ, motivo));
        if (x) note(x.note, occ ? `«${s.nome}»: insediato.` : `«${s.nome}» resta vuoto.`);
        return !!x;
      }} />
      <Elettori s={s} dati={dati} busy={busy} onSalva={(righe) => poi(() => regniApi.elettori(s.id, righe), "Elettori salvati.")} />
      {modifica
        ? <SeggioForm s={s} dati={dati} busy={busy} onAnnulla={() => setModifica(false)}
            onSalva={async (b) => { const x = await poi(() => regniApi.modificaSeggio(s.id, b)); if (x) { note(x.note, "Seggio salvato."); setModifica(false); } return !!x; }} />
        : (
          <div className="row">
            <button type="button" className="btn ghost rg-mini" disabled={busy} onClick={() => setModifica(true)}>Modifica il seggio</button>
            <span className="spacer" />
            <button type="button" className="btn danger rg-mini" disabled={busy} onClick={async () => {
              if (!await conferma(`Eliminare il seggio «${s.nome}»? Chi siede perde il suo titolo.`)) return;
              const x = await poi(() => regniApi.eliminaSeggio(s.id));
              if (x) note(x.note, `Seggio «${s.nome}» eliminato.`);
            }}>Elimina</button>
          </div>
        )}
      <div className="mi-blocco">
        <span className="label">Storia del seggio</span>
        <Storia eventi={r.storia.filter((e) => e.seggio_id === s.id)} vuoto="Nessun insediamento." />
      </div>
    </div>
  );
}

/* ---------------- successione e insedia ---------------- */
function PropostaSuccessione({ s, dati, busy, onInsedia }: {
  s: Seggio; dati: Dati; busy: boolean; onInsedia: (occ: ReturnType<typeof chiDa>, motivo: string) => Promise<boolean>;
}) {
  const { run } = useAzione();
  const [prop, setProp] = useState<Successione | null>(null);
  const [chi, setChi] = useState("");
  const [motivo, setMotivo] = useState("");
  const proponi = async () => { const x = await run(() => regniApi.successione(s.id)); if (x) setProp(x); };
  return (
    <div className="mi-blocco">
      <span className="label" title="Il programma propone, il Master decide; l'usurpazione è sempre possibile">Successione</span>
      {prop ? (
        <div className="rg-prop">
          <p className="small">{prop.testo}</p>
          {prop.candidati.length > 0 && (
            <div className="mi-chips">
              <span className="xs muted">Candidati:</span>
              {prop.candidati.map((c) => (
                <button key={`${c.tipo}${c.id}`} type="button" className="chip" title={`Via ${c.via}: sceglilo`} onClick={() => setChi(chiave(c.tipo, c.id))}>{c.nome}</button>
              ))}
            </div>
          )}
        </div>
      ) : <div><button type="button" className="btn ghost rg-mini" disabled={busy} onClick={proponi}>Proponi la successione</button></div>}
      <div className="mi-veloce">
        <SceltaChi dati={dati} tipi={["pg", "npc", "creatura"]} value={chi} onChange={setChi} label="Chi siede" vuota="Chi siede…" disabled={busy} />
        <input className="input" placeholder="motivo (successione, elezione, usurpazione…)" aria-label="Motivo" maxLength={500} value={motivo} disabled={busy} onChange={(e) => setMotivo(e.target.value)} />
        <div className="row">
          <button type="button" className="btn primary rg-mini" disabled={busy || !chi} title={chi === chiaveChi(s.occupante) ? "Chi siede già: gli rinnovi il mandato" : "Siede adesso, riceve il titolo del seggio"}
            onClick={async () => { if (await onInsedia(chiDa(chi), motivo.trim())) { setChi(""); setMotivo(""); setProp(null); } }}>
            {chi && chi === chiaveChi(s.occupante) ? "Rinnova il mandato" : "Insedia"}</button>
          {s.occupante && <button type="button" className="btn ghost rg-mini" disabled={busy} title="Chi siede lo lascia e perde il titolo"
            onClick={async () => { if (await conferma(`Lasciare vuoto «${s.nome}»?`) && await onInsedia(null, motivo.trim())) { setMotivo(""); setProp(null); } }}>Lascia vuoto</button>}
        </div>
      </div>
    </div>
  );
}

/* ---------------- elettori ---------------- */
function Elettori({ s, dati, busy, onSalva }: { s: Seggio; dati: Dati; busy: boolean; onSalva: (righe: { tipo: "seggio" | "gruppo"; id: number }[]) => Promise<unknown> }) {
  const [righe, setRighe] = useState(s.elettori.map((e) => chiave(e.tipo, e.id)));
  const [nuovo, setNuovo] = useState("");
  const opz = [
    ...tuttiSeggi(dati).filter((x) => x.id !== s.id).map((x) => ({ k: chiave("seggio", x.id), nome: x.nome, g: "Seggi" })),
    ...dati.gruppi.map((x) => ({ k: chiave("gruppo", x.id), nome: x.nome, g: "Gruppi (chi ne fa parte)" })),
  ];
  const nome = (k: string) => opz.find((o) => o.k === k)?.nome ?? s.elettori.find((e) => chiave(e.tipo, e.id) === k)?.nome ?? k;
  const cambiato = righe.join() !== s.elettori.map((e) => chiave(e.tipo, e.id)).join();
  return (
    <div className="mi-blocco">
      <span className="label" title="Chi siede in altri seggi o chi fa parte di un gruppo (ogni torre di Valheim elegge il suo arcialchimista). Nessuno = sceglie il Master">Chi sceglie</span>
      <div className="mi-chips">
        {righe.length === 0 && <span className="small muted">Il Master.</span>}
        {righe.map((k) => (
          <span key={k} className="chip">{nome(k)}
            <button type="button" className="rg-x" aria-label={`Togli ${nome(k)}`} disabled={busy} onClick={() => setRighe((xs) => xs.filter((x) => x !== k))}>✕</button>
          </span>
        ))}
      </div>
      <div className="rg-riga-mod">
        <select className="input" aria-label="Elettore" value={nuovo} disabled={busy} onChange={(e) => setNuovo(e.target.value)}>
          <option value="">Aggiungi chi sceglie…</option>
          {["Seggi", "Gruppi (chi ne fa parte)"].map((g) => (
            <optgroup key={g} label={g}>{opz.filter((o) => o.g === g && !righe.includes(o.k)).map((o) => <option key={o.k} value={o.k}>{o.nome}</option>)}</optgroup>
          ))}
        </select>
        <button type="button" className="btn ghost rg-mini" disabled={busy || !nuovo} onClick={() => { setRighe((xs) => [...xs, nuovo]); setNuovo(""); }}>Aggiungi</button>
        <span className="spacer" />
        <button type="button" className="btn primary rg-mini" disabled={busy || !cambiato}
          onClick={() => onSalva(righe.map((k) => { const [tipo, id] = k.split(":"); return { tipo: tipo as "seggio" | "gruppo", id: Number(id) }; }))}>Salva</button>
      </div>
    </div>
  );
}

/* ---------------- il modulo del seggio ---------------- */
type Corpo = Parameters<typeof regniApi.modificaSeggio>[1];
function SeggioForm({ s, dati, busy, onSalva, onAnnulla }: { s?: Seggio; dati: Dati; busy: boolean; onSalva: (b: Corpo) => Promise<boolean>; onAnnulla: () => void }) {
  const [nome, setNome] = useState(s?.nome ?? "");
  const [descrizione, setDescrizione] = useState(s?.descrizione ?? "");
  const [titolo, setTitolo] = useState<number | null>(s?.titolo?.id ?? null);
  const [legge, setLegge] = useState<number | null>(s?.legge?.id ?? null);
  const [mandato, setMandato] = useState<number | null | undefined>(s?.mandato_s ?? null);
  const [ordine, setOrdine] = useState(String(s?.ordine ?? 0));
  const [facolta, setFacolta] = useState<string[]>(s?.facolta ?? []);
  const ord = Number(ordine);
  const errore = !nome.trim() ? "Dai un nome al seggio." : mandato === undefined ? "Il mandato non è valido." : !Number.isInteger(ord) ? "L'ordine è un numero intero." : "";
  return (
    <form className="mi-form" onSubmit={(e) => {
      e.preventDefault();
      if (!errore) onSalva({ nome: nome.trim(), descrizione: descrizione.trim(), titolo_id: titolo, legge_id: legge, mandato_s: mandato ?? null, ordine: ord, facolta });
    }}>
      <Campo label="Nome"><input className="input" value={nome} maxLength={120} onChange={(e) => setNome(e.target.value)} /></Campo>
      <Campo label="Ordine" title="In che posizione si elenca fra i seggi del regno"><input className="input num" inputMode="numeric" value={ordine} onChange={(e) => setOrdine(e.target.value)} /></Campo>
      <Campo label="Descrizione" largo><input className="input" value={descrizione} onChange={(e) => setDescrizione(e.target.value)} /></Campo>
      <Campo label="Titolo" title="Chi siede riceve questo titolo del catalogo e lo perde quando lascia il seggio; vuoto = nessun titolo">
        <SceltaId opzioni={vociDi(dati, "titolo")} value={titolo} onChange={setTitolo} vuota="Nessuno" label="Titolo" />
      </Campo>
      <Campo label="Legge di successione" title="Chi può succedere e chi sceglie">
        <SceltaId opzioni={pezziDi(dati, "legge_successione", legge)} value={legge} onChange={setLegge} vuota="Nessuna" label="Legge di successione" />
      </Campo>
      <Campo label="Mandato" title="Sull'orologio della campagna (un anno = 360 giorni); vuoto = a vita">
        <DurataLunga valore={s?.mandato_s ?? null} onChange={setMandato} placeholder="a vita" label="Mandato" />
      </Campo>
      <fieldset className="mi-fs">
        <legend className="label">Facoltà</legend>
        {dati.pezzi.facolta.map((f) => (
          <label key={f.codice} className="mi-check small" title={f.descrizione}>
            <input type="checkbox" checked={facolta.includes(f.codice)} onChange={(e) => setFacolta((xs) => (e.target.checked ? [...xs, f.codice] : xs.filter((x) => x !== f.codice)))} />
            {f.codice === "estende_missioni" ? "Estende le missioni al regno" : f.codice}
          </label>
        ))}
      </fieldset>
      <div className="row mi-largo">
        <button type="button" className="btn ghost" onClick={onAnnulla}>Annulla</button>
        <span className="spacer" />
        {errore && <span className="hint bad" role="alert">{errore}</span>}
        <button type="submit" className="btn primary" disabled={busy || !!errore}>{s ? "Salva" : "Crea"}</button>
      </div>
    </form>
  );
}
