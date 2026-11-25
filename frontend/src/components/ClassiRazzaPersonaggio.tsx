/* Le classi e la razza di un personaggio (passo 11; D6, D18, D59). Sopra, le classi del catalogo che ha acquisito, dalla
   prima: l'ultima è la sua classe attuale. Poi la razza del catalogo. Passando sopra si legge che cosa cambiano ai
   numeri e che cosa concedono (già nel calcolo). Il Master dà una classe o sceglie la razza **dal catalogo, oppure
   creandola al volo** scrivendone il nome; il giocatore le propone, e la proposta arriva al Master fra le richieste.
   Sotto, in grigio, classe e razza scritte sulla scheda prima del catalogo: dato di prima, solo da leggere. */
import { useId, useState } from "react";
import { classiApi, razzeApi, richiesteCatalogoApi, type ClassePosseduta, type Quale, type TipoVoce } from "../api/classi";
import type { Character } from "../api/types";
import { NOME_TIPO, motivoNonDareClasse, riconosci, rigaClasse, type Scelta } from "../lib/classi";
import { rarityKey } from "../lib/format";
import { bonusDi, bonusTesti } from "../lib/titoli";
import { useBusy } from "../lib/useCharacter";
import { Kv, OgOpts, OgRow, OgTipHead, TipLayer, initials, useOgTip } from "./og";
import { InlineError } from "./Status";
import { useToast } from "./Toast";
import { Win } from "./Win";

type Aperto = { cosa: "classe" | "razza" | "proponi"; scelte: Scelta[]; tipo: TipoVoce } | null;

export function ClassiRazzaPersonaggio({ c, master, onChange }: { c: Character; master: boolean; onChange: (c: Character) => void }) {
  const toast = useToast();
  const { busy, error, setError, run } = useBusy();
  const { tip, tipId, bind } = useOgTip<number>();
  const tipK = tip ? c.classi.find((k) => k.id === tip.key) : undefined;
  const [aperto, setAperto] = useState<Aperto>(null);
  const [testo, setTesto] = useState("");
  const [livello, setLivello] = useState("");
  const [descrizione, setDescrizione] = useState("");
  const [motivo, setMotivo] = useState("");

  async function apri(cosa: "classe" | "razza" | "proponi", tipo: TipoVoce) {
    setError(null); setTesto(""); setLivello(""); setDescrizione(""); setMotivo("");
    const scelte = await run(() => (tipo === "classe" ? classiApi.scelte() : razzeApi.scelte()));
    if (scelte) setAperto({ cosa, scelte, tipo });
  }
  const trovata = aperto ? riconosci(testo, aperto.scelte) : null;
  const quale = (): Quale | null => (!trovata ? null : "id" in trovata ? { id: trovata.id } : { nome: trovata.nuovo });
  const nonSiPuo = aperto?.tipo === "classe" && trovata && "id" in trovata ? motivoNonDareClasse(trovata, c.classi)
    : aperto?.tipo === "razza" && trovata && "id" in trovata && c.razza?.id === trovata.id ? "È già la sua razza." : "";
  const liv = livello.trim() ? Number(livello) : null;
  const livGuasto = liv != null && (!Number.isInteger(liv) || liv < 1);

  async function conferma() {
    const q = quale();
    if (!aperto || !q || nonSiPuo || livGuasto) return;
    if (aperto.cosa === "proponi") {
      const t = await run(() => richiesteCatalogoApi.proponi({
        tipo: aperto.tipo, pg_id: c.id, ...("id" in q ? { voce_id: q.id } : { nome: q.nome, descrizione: descrizione.trim() }),
        ...(aperto.tipo === "classe" && liv != null ? { livello: liv } : {}), motivazione: motivo.trim() }));
      if (!t) return;
      setAperto(null);
      toast("RICHIESTA", [`Proposta mandata al Master: ${t.title}. La trovi fra le tue richieste.`]);
      return;
    }
    const r = await run(() => (aperto.cosa === "classe" ? classiApi.dai(c.id, q, liv) : razzeApi.delPg(c.id, q)));
    if (!r) return;
    onChange(r.character);
    setAperto(null);
    const nome = aperto.cosa === "classe" ? r.character.classe : r.character.razza?.nome ?? "";
    toast(aperto.cosa === "classe" ? "CLASSE" : "RAZZA",
          [aperto.cosa === "classe" ? `${c.name} acquisisce la classe «${nome}»: è la sua classe attuale.` : `${c.name} è di razza «${nome}».`,
           ...(r.creata ? [`«${nome}» è nata adesso nel catalogo, come abbozzo: completala in Mondo → Catalogo.`] : []), ...r.note], { gold: true });
  }
  async function togliClasse(k: ClassePosseduta) {
    if (!window.confirm(`Togliere la classe «${k.nome}» a ${c.name}? Smette di valere ciò che concede in modo vincolato; ciò che gli ha consegnato resta.`)) return;
    const r = await run(() => classiApi.togli(c.id, k.classe_id));
    if (!r) return;
    onChange(r.character);
    toast("CLASSE", [`«${k.nome}» tolta a ${c.name}.`, ...r.note]);
  }
  async function correggi(k: ClassePosseduta) {
    const v = window.prompt(`A che livello ${c.name} ha ottenuto «${k.nome}»?`, String(k.livello_ottenuta));
    if (v == null) return;
    const n = Number(v);
    if (!Number.isInteger(n) || n < 1) { setError("Il livello è un numero intero, da 1 in su."); return; }
    const r = await run(() => classiApi.correggi(c.id, k.classe_id, n));
    if (r) onChange(r.character);
  }
  async function togliRazza() {
    if (!c.razza || !window.confirm(`Togliere a ${c.name} la razza «${c.razza.nome}»? Smette di valere ciò che concede in modo vincolato; ciò che gli ha consegnato resta.`)) return;
    const r = await run(() => razzeApi.delPg(c.id, null));
    if (!r) return;
    onChange(r.character);
    toast("RAZZA", [`${c.name} non ha più una razza del catalogo.`, ...r.note]);
  }

  const razzaVecchia = c.profile?.razza ?? "";
  return (
    <div className="og-tab">
      <Win og title="Classi">
        <div className="og-info">
          <Kv k="Classe attuale">{c.classe || "nessuna"}</Kv>
          <Kv k="Classi acquisite">{c.classi.length}</Kv>
        </div>
        <div className="og-list scroll-y">
          {c.classi.length ? c.classi.map((k) => (
            <OgRow key={k.id} rarity={rarityKey(k.rarita_nome) || undefined} icon={initials(k.nome)} name={k.nome} dim={!k.attuale}
              label={`Classe ${k.nome}, ottenuta al livello ${k.livello_ottenuta}${k.attuale ? ", classe attuale" : ""}`}
              meta={<>{rigaClasse(k)}
                {bonusDi(k.concessioni).length > 0 && <> · <span className="og-good">{bonusDi(k.concessioni).map((m) => m.testo).join(" · ")}</span></>}
                {k.concessioni.length > 0 && <> · concede {k.concessioni.map((x) => `${x.oggetto}${x.vale === false ? " (non vale ora)" : ""}`).join(", ")}</>}</>}
              tipProps={bind(k.id)} />
          )) : <div className="og-empty">Nessuna classe del catalogo.</div>}
        </div>
        {master && c.classi.length > 0 && (
          <ul className="tt-togli">
            {c.classi.map((k) => (
              <li key={k.id} className="row small">
                <span className="spacer">{k.nome} <span className="muted">· Lv {k.livello_ottenuta}</span></span>
                <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Correggi il livello a cui ha ottenuto ${k.nome}`}
                  title="Corregge il livello a cui l'ha ottenuta" onClick={() => correggi(k)}>Livello</button>
                <button type="button" className="btn ghost tv-mini" disabled={busy} aria-label={`Togli la classe ${k.nome}`}
                  title="Toglie la classe dall'elenco: le concessioni vincolate si ricalcolano; ciò che ha consegnato resta" onClick={() => togliClasse(k)}>Togli</button>
              </li>
            ))}
          </ul>
        )}
        <div className="og-info">
          <Kv k="Razza"><span title={c.razza ? [c.razza.descrizione, ...bonusTesti(c.razza.concessioni), ...c.razza.concessioni.map((x) => x.testo)].filter(Boolean).join("\n") : undefined}>
            {c.razza ? `${c.razza.nome}${c.razza.archiviata ? " (archiviata)" : ""}` : "nessuna"}</span></Kv>
        </div>
        {!aperto && (
          <div className="row">
            {master && <>
              <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => apri("classe", "classe")}>+ Dai classe</button>
              <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => apri("razza", "razza")}>{c.razza ? "Cambia razza" : "Scegli razza"}</button>
              {c.razza && <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={togliRazza}>Togli razza</button>}
            </>}
            {!master && <>
              <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => apri("proponi", "classe")}>Proponi una classe</button>
              <button type="button" className="btn ghost tv-mini" disabled={busy} onClick={() => apri("proponi", "razza")}>Proponi una razza</button>
            </>}
          </div>
        )}
        {aperto && (
          <div className="stack">
            <SceltaVoce tipo={aperto.tipo} scelte={aperto.scelte} testo={testo} onTesto={setTesto} proposta={aperto.cosa === "proponi"} motivo={nonSiPuo} />
            {aperto.tipo === "classe" && (
              <label className="field">
                <span className="label">Ottenuta al livello</span>
                <input className="input num" inputMode="numeric" value={livello} placeholder={`${c.level} (il livello di adesso)`}
                       aria-invalid={livGuasto} onChange={(e) => setLivello(e.target.value)} />
              </label>
            )}
            {aperto.cosa === "proponi" && <>
              {trovata && "nuovo" in trovata && (
                <label className="field">
                  <span className="label">Che cos'è</span>
                  <textarea className="input" rows={2} maxLength={4000} value={descrizione} placeholder="Descrivila: la legge il Master quando decide"
                            onChange={(e) => setDescrizione(e.target.value)} />
                </label>
              )}
              <label className="field">
                <span className="label">Perché</span>
                <textarea className="input" rows={2} maxLength={2000} value={motivo} onChange={(e) => setMotivo(e.target.value)} />
              </label>
            </>}
            <div className="row">
              <button type="button" className="btn primary" disabled={busy || !trovata || !!nonSiPuo || livGuasto} onClick={conferma}>
                {aperto.cosa === "proponi" ? "Manda al Master" : trovata && "nuovo" in trovata ? "Crea e assegna" : "Assegna"}</button>
              <button type="button" className="btn ghost" onClick={() => setAperto(null)}>Annulla</button>
            </div>
          </div>
        )}
        <InlineError message={error} />
        <p className="footnote">L'ultima classe acquisita è la classe attuale; una specializzazione porta con sé ciò che la classe madre concede in modo vincolato. Ciò che una classe concede in modo vincolato vale solo finché è l'attuale (o la madre dell'attuale); il resto è stato consegnato e resta. I bonus sono già nel calcolo.{master ? " I cataloghi sono in Mondo → Catalogo → Classi e Razze." : " Classe e razza le assegna il Master: puoi proporle."}</p>
      </Win>
      {tip && tipK && (
        <TipLayer id={tipId} anchor={tip.el} border={tipK.rarita_nome ? `var(--r-${rarityKey(tipK.rarita_nome)})` : undefined}>
          <OgTipHead name={tipK.nome} rarity={rarityKey(tipK.rarita_nome) || undefined} />
          <Kv k="Classe">{rigaClasse(tipK)}{tipK.archiviata ? " (archiviata)" : ""}</Kv>
          {tipK.descrizione && <OgOpts lines={[tipK.descrizione]} />}
          <div className="og-sep">Ai numeri</div>
          {bonusDi(tipK.concessioni).length ? <OgOpts lines={bonusTesti(tipK.concessioni)} /> : <span className="muted">Niente.</span>}
          {tipK.concessioni.length > 0 && <><div className="og-sep">Concede</div>
            <OgOpts lines={tipK.concessioni.map((x) => `${x.testo}${x.ereditata ? " · dalla classe madre" : ""}${x.vale === false ? " · non vale ora: non è la classe attuale" : ""}`)} /></>}
        </TipLayer>
      )}
      {(c.classe_vecchia || razzaVecchia) && (
        <p className="small muted tt-vecchi" role="note"
           title="Non si convertono e nessuna regola li legge (D59): restano leggibili finché le colonne non si tolgono">
          Scritti sulla scheda prima del catalogo (dato di prima, non contano):
          {c.classe_vecchia && <> classe <b>{c.classe_vecchia}</b></>}{c.classe_vecchia && razzaVecchia ? " ·" : ""}
          {razzaVecchia && <> razza <b>{razzaVecchia}</b></>}.
        </p>
      )}
    </div>
  );
}

/** Il campo «scegli dal catalogo o scrivi un nome nuovo»: dice subito che cosa indica il testo. */
export function SceltaVoce({ tipo, scelte, testo, onTesto, proposta, motivo }: {
  tipo: TipoVoce; scelte: Scelta[]; testo: string; onTesto: (v: string) => void;
  /** vero = chi scrive propone (un giocatore); falso = crea e assegna (il Master) */
  proposta?: boolean; motivo?: string;
}) {
  const id = useId();
  const r = riconosci(testo, scelte);
  const cosa = NOME_TIPO[tipo].toLowerCase();
  return (
    <label className="field">
      <span className="label">{NOME_TIPO[tipo]}: scegli dal catalogo o scrivi un nome nuovo</span>
      <input className="input" list={id} value={testo} maxLength={120} autoComplete="off" placeholder={`Cerca una ${cosa} o scrivine una nuova`}
             onChange={(e) => onTesto(e.target.value)} />
      <datalist id={id}>{scelte.filter((s) => !s.archiviata).map((s) => <option key={s.id} value={s.nome} />)}</datalist>
      <span className={`hint${motivo ? " bad" : ""}`} role="status">
        {motivo ? motivo
          : !r ? `${scelte.length} nel catalogo. Valgono anche gli altri nomi.`
          : "id" in r ? `Nel catalogo: «${r.nome}».`
          : proposta ? `«${r.nuovo}» non è nel catalogo: la proponi come ${cosa} nuova.`
          : `«${r.nuovo}» non è nel catalogo: nasce adesso, come abbozzo da completare.`}
      </span>
    </label>
  );
}
