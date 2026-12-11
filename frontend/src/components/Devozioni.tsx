/* La devozione (D137). Gli dei di cui un PG o un PNG è devoto, come i titoli: il nome e, passando sopra, ciò che il dio
   dà (le statistiche e le concessioni, già nel calcolo). Il Master rende devoto di un dio del catalogo, anche di più
   dei, e toglie la devozione: ciò che il dio concede in modo vincolato se ne va con lei, il resto resta. Ciò che un dio
   dà si scrive in Mondo → Magia → Dei e domini. */
import { useState } from "react";
import { catalogoApi, type DioDef } from "../api/catalogo";
import { devozioneApi, type Devozione } from "../api/devozione";
import type { EsemplareFonti } from "../api/famigli";
import type { Character, Npc } from "../api/types";
import { cosaDa, motivoNonDevoto } from "../lib/devozione";
import { useBusy } from "../lib/useCharacter";
import { Kv, OgOpts, OgRow, OgTipHead, TipLayer, initials, useOgTip } from "./og";
import { SceltaRicerca } from "./SceltaRicerca";
import { InlineError } from "./Status";
import { useToast } from "./Toast";
import { Win } from "./Win";
import { conferma as chiediConferma } from "../lib/conferma";

const AIUTO = "Ciò che il dio concede in modo vincolato vale finché il personaggio gli è devoto; il resto gli viene consegnato una volta, e resta suo.";

function Devozioni({ nome, devozioni, master, dai, togli }: {
  nome: string; devozioni: Devozione[]; master: boolean;
  dai: (dioId: number) => Promise<string[] | null>; togli: (dioId: number) => Promise<string[] | null>;
}) {
  const toast = useToast();
  const { busy, error, run } = useBusy();
  const { tip, tipId, bind } = useOgTip<number>();
  const [dei, setDei] = useState<DioDef[] | null>(null);
  const [aperto, setAperto] = useState(false);
  const [scelto, setScelto] = useState<number | null>(null);
  const tipD = tip ? devozioni.find((d) => d.id === tip.key) : undefined;

  async function apri() {
    setAperto(true);
    const r = await run(() => catalogoApi.magia());
    if (r) {
      setDei(r.dei);
      setScelto(r.dei.find((g) => !motivoNonDevoto(g, devozioni))?.id ?? null);
    }
  }
  async function conferma() {
    if (scelto == null) return;
    const dio = dei?.find((g) => g.id === scelto);
    const note = await run(() => dai(scelto));
    if (!note) return;
    setAperto(false);
    toast("DEVOZIONE", [`${nome} è devoto di «${dio?.nome ?? ""}».`, ...note], { gold: true });
  }
  async function via(d: Devozione) {
    if (!await chiediConferma(`Togliere a ${nome} la devozione a «${d.nome}»? Smette di valere ciò che il dio concede in modo vincolato; ciò che gli ha consegnato resta.`)) return;
    const note = await run(() => togli(d.dio_id));
    if (note) toast("DEVOZIONE", [`${nome} non è più devoto di «${d.nome}».`, ...note]);
  }

  return (
    <>
      <div className="og-list scroll-y">
        {devozioni.length ? devozioni.map((d) => (
          <OgRow key={d.id} icon={initials(d.nome)} name={d.nome} label={`Devoto di ${d.nome}`}
            meta={<>{d.dominio || "senza dominio"}{d.archiviato ? " · archiviato" : ""}
              {cosaDa(d).length > 0 && <> · dà {[...d.statistiche.map((s) => s.codice || s.nome), ...d.concessioni.map((c) => c.oggetto)].join(", ")}</>}</>}
            tipProps={bind(d.id)} />
        )) : <div className="og-empty">Non è devoto di nessun dio.</div>}
      </div>
      {master && devozioni.length > 0 && (
        <ul className="tt-togli">
          {devozioni.map((d) => (
            <li key={d.id} className="row small">
              <span className="spacer">{d.nome}</span>
              <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Togli la devozione a ${d.nome}`}
                title="Toglie la devozione: smette di valere ciò che il dio concede in modo vincolato; ciò che ha consegnato resta" onClick={() => via(d)}>Togli</button>
            </li>
          ))}
        </ul>
      )}
      {master && !aperto && <div className="row"><button type="button" className="btn ghost tv-mini" disabled={busy} onClick={apri}>+ Rendi devoto</button></div>}
      {master && aperto && (
        !dei ? <p className="small muted">{error ? "" : "Caricamento degli dei…"}</p> : (
          <div className="row">
            {/* A: si cerca scrivendo; un nome nuovo crea il dio (con il suo dominio, «Dominio di …», D152), poi «Rendi devoto» */}
            <SceltaRicerca label="Dio del catalogo" placeholder="Cerca un dio…" value={scelto == null ? "" : String(scelto)}
              onChange={(v) => setScelto(v ? Number(v) : null)}
              opzioni={dei.filter((g) => !g.archiviata && !motivoNonDevoto(g, devozioni))
                .map((g) => ({ value: String(g.id), nome: `${g.nome}${g.dominio ? ` (${g.dominio})` : ""}`, alias: [g.nome, ...g.alias], dettaglio: g.epiteto || undefined }))}
              crea={{ etichetta: (t) => `+ Crea il dio «${t}»`, fai: async (nome) => {
                const r = await catalogoApi.creaDio({ nome });
                setDei(r.dei);
                toast("CATALOGO", [`«${nome}» è nel catalogo, con il suo dominio: completalo in Mondo → Catalogo → Magia → Dei.`], { gold: true });
                return r.id != null ? String(r.id) : undefined;
              } }} />
            <button type="button" className="btn primary" disabled={busy || scelto == null} onClick={conferma}>Rendi devoto</button>
            <button type="button" className="btn ghost" onClick={() => setAperto(false)}>Annulla</button>
          </div>
        )
      )}
      <InlineError message={error} />
      {tip && tipD && <TipLayer id={tipId} anchor={tip.el}><DevozioneTip d={tipD} /></TipLayer>}
    </>
  );
}

function DevozioneTip({ d }: { d: Devozione }) {
  return (
    <>
      <OgTipHead name={d.nome} />
      {d.epiteto && <Kv k="Epiteto">{d.epiteto}</Kv>}
      <Kv k="Dominio">{d.dominio || "nessuno"}</Kv>
      <div className="og-sep">Dà a chi gli è devoto</div>
      {cosaDa(d).length ? <OgOpts lines={cosaDa(d)} /> : <span className="muted">Niente, per ora.</span>}
    </>
  );
}

/** La sezione «Devozione» della scheda di un PG. */
export function DevozioniPersonaggio({ c, master, onChange }: { c: Character; master: boolean; onChange: (c: Character) => void }) {
  const devozioni = c.devozioni ?? [];
  return (
    <div className="og-tab">
      <Win og title="Devozione">
        <div className="og-info"><Kv k="Dei">{devozioni.length}</Kv></div>
        <Devozioni nome={c.name} devozioni={devozioni} master={master}
          dai={async (id) => { const r = await devozioneApi.daiPg(c.id, id); onChange(r.character); return r.note; }}
          togli={async (id) => { const r = await devozioneApi.togliPg(c.id, id); onChange(r.character); return r.note; }} />
        <p className="footnote">Passa sopra un dio per ciò che dà. {AIUTO}{master ? " Ciò che un dio dà si scrive in Mondo → Magia → Dei e domini." : ""}</p>
      </Win>
    </div>
  );
}

/** D522: la devozione di un esemplare di creatura, nel pannello del pet. */
export function DevozioniEsemplare({ e, onChange }: { e: EsemplareFonti; onChange: (e: EsemplareFonti) => void }) {
  return (
    <div className="ms-block" title={AIUTO}>
      <span className="label">Devozione</span>
      <Devozioni nome={e.nome} devozioni={e.devozioni} master
        dai={async (id) => { const r = await devozioneApi.daiEsemplare(e.id, id); onChange(r.creatura); return r.note; }}
        togli={async (id) => { const r = await devozioneApi.togliEsemplare(e.id, id); onChange(r.creatura); return r.note; }} />
    </div>
  );
}

/** La devozione di un PNG, nella schermata dell'archivio. */
export function DevozioniPng({ npc, onChange }: { npc: Npc; onChange: (n: Npc) => void }) {
  return (
    <div className="ms-block" title={AIUTO}>
      <span className="label">Devozione</span>
      <Devozioni nome={npc.name} devozioni={npc.devozioni ?? []} master
        dai={async (id) => { const r = await devozioneApi.daiPng(npc.id, id); onChange(r.npc); return r.note; }}
        togli={async (id) => { const r = await devozioneApi.togliPng(npc.id, id); onChange(r.npc); return r.note; }} />
    </div>
  );
}
