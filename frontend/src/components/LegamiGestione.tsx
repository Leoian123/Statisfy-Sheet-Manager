// Finestra del Master «Mappa dei legami» (area Master → Sessioni e regole): le piccole regole della mappa senza
// toccare il codice. Tipi di legame (nome, colore, ordine, nascosti, propri), chi vede i legami nuovi e cosa aspetta
// il Master nella mappa. Ogni risposta del server è lo stato intero: si sostituisce e basta.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../api/client";
import { gestioneApi, type Impostazioni, type TipoGestito, type Tono } from "../api/legami";
import { TONO_VAR } from "../lib/legami";
import { useBusy } from "../lib/useCharacter";
import { InlineError, Loading } from "./Status";
import { Win } from "./Win";
import "../styles/gestione-legami.css";

const TONI: [Tono, string][] = [["positivo", "Positivo"], ["neutro", "Neutro"], ["teso", "Teso"], ["negativo", "Ostile"]];

const legami = (n: number) => `${n} ${n === 1 ? "legame" : "legami"}`;

export function LegamiWin() {
  const [st, setSt] = useState<Impostazioni | null>(null);
  const [errore, setErrore] = useState<string | null>(null);
  const { busy, error, run } = useBusy();
  const [nome, setNome] = useState("");
  const [tono, setTono] = useState<Tono>("positivo");

  useEffect(() => {
    let vivo = true;
    gestioneApi.leggi().then((r) => { if (vivo) setSt(r); }).catch((e) => { if (vivo) setErrore(errorText(e)); });
    return () => { vivo = false; };
  }, []);

  async function fai(fn: () => Promise<Impostazioni>) {
    const r = await run(fn);
    if (r) setSt(r);
    return r;
  }

  async function aggiungi(e: React.FormEvent) {
    e.preventDefault();
    if (!nome.trim()) return;
    if (await fai(() => gestioneApi.nuovoTipo({ label: nome.trim(), tono }))) setNome("");
  }

  const testa = <Link className="btn ghost" to="/legami">Apri la mappa</Link>;
  if (errore) return <Win title="Mappa dei legami" right={testa}><InlineError message={errore} /></Win>;
  if (!st) return <Win title="Mappa dei legami" right={testa}><Loading text="Caricamento…" /></Win>;

  const r = st.riepilogo;
  return (
    <Win title="Mappa dei legami" right={testa}>
      <div className="gl-riep">
        <Link to="/legami" className={`chip ${r.persone_da_collegare ? "warn" : "good"}`}
              title="Persone scritte dai giocatori che non hai ancora collegato a un PNG dell'archivio">
          {r.persone_da_collegare ? `${r.persone_da_collegare} da collegare a un PNG` : "Nessuna persona da collegare"}
        </Link>
        <Link to="/legami" className="chip muted"
              title={`${legami(r.legami)} in tutto, ${r.legami_giocatori} scritti dai giocatori`}>
          {r.legami_giocatori_privati} dei giocatori visti solo da loro
        </Link>
        <Link to="/legami" className="chip violet" title="Verità nascoste dietro i legami: quante e quante già scoperte da qualcuno">
          🔒 {r.segreti} {r.segreti === 1 ? "segreto" : "segreti"} · {r.segreti_rivelati} scoperti
        </Link>
      </div>

      <div className="gl-regole">
        <label className="gl-regola">
          <span>I tuoi legami nuovi li vedono</span>
          <select className="input" value={st.vis_master} disabled={busy}
                  onChange={(e) => fai(() => gestioneApi.regole({ vis_master: e.target.value as "tutti" | "nessuno" }))}>
            <option value="tutti">tutti i giocatori</option>
            <option value="nessuno">solo tu</option>
          </select>
        </label>
        <label className="gl-regola">
          <span>Quelli scritti dai giocatori li vedono</span>
          <select className="input" value={st.vis_giocatori} disabled={busy}
                  onChange={(e) => fai(() => gestioneApi.regole({ vis_giocatori: e.target.value as "tutti" | "nessuno" }))}>
            <option value="nessuno">solo chi li scrive (e tu)</option>
            <option value="tutti">tutti i giocatori</option>
          </select>
        </label>
        <p className="hint">Vale per i legami nuovi: quelli che ci sono già li cambi dalla mappa, uno per uno.</p>
      </div>

      <div className="gl-tipi-h">
        <span className="label">Tipi di legame</span>
        <span className="small muted">{st.tipi.filter((t) => !t.nascosto).length} disponibili</span>
      </div>
      <ul className="gl-tipi scroll-y" style={{ "--scroll-max": "min(50vh, 420px)" } as React.CSSProperties}>
        {st.tipi.map((t, i) => (
          <TipoRiga key={t.key} t={t} tutti={st.tipi} primo={i === 0} ultimo={i === st.tipi.length - 1} busy={busy} fai={fai} />
        ))}
      </ul>

      <form className="gl-nuovo" onSubmit={aggiungi}>
        <input className="input" value={nome} maxLength={30} onChange={(e) => setNome(e.target.value)}
               placeholder="Tipo nuovo, es. «Patto di sangue»" aria-label="Nome del tipo nuovo" />
        <select className="input gl-tono" value={tono} onChange={(e) => setTono(e.target.value as Tono)}
                style={{ color: TONO_VAR[tono] }} aria-label="Colore della freccia">
          {TONI.map(([k, l]) => <option key={k} value={k}>{l}</option>)}
        </select>
        <button className="btn primary" type="submit" disabled={busy || !nome.trim()}>Aggiungi</button>
      </form>
      <InlineError message={error} />
    </Win>
  );
}

function TipoRiga({ t, tutti, primo, ultimo, busy, fai }: {
  t: TipoGestito; tutti: TipoGestito[]; primo: boolean; ultimo: boolean; busy: boolean;
  fai: (fn: () => Promise<Impostazioni>) => Promise<Impostazioni | undefined>;
}) {
  const [label, setLabel] = useState(t.label);
  const [elimina, setElimina] = useState(false);
  const altri = tutti.filter((x) => x.key !== t.key);
  const [dove, setDove] = useState(altri.find((x) => !x.nascosto && x.tono === t.tono)?.key ?? altri[0]?.key ?? "");
  useEffect(() => setLabel(t.label), [t.label]);
  const usato = t.usati + t.segreti;

  function rinomina() {
    const v = label.trim();
    if (!v || v === t.label) { setLabel(t.label); return; }
    fai(() => gestioneApi.modificaTipo(t.key, { label: v })).then((r) => { if (!r) setLabel(t.label); });
  }

  const uso = `${legami(t.usati)}${t.segreti ? ` · ${t.segreti} segreti` : ""}`;
  return (
    <li className={`gl-tipo${t.nascosto ? " nascosto" : ""}`}>
      <div className="gl-tipo-r">
        <button className="gl-pallino" type="button" disabled={busy} style={{ background: TONO_VAR[t.tono] }}
                title={`Colore: ${TONI.find(([k]) => k === t.tono)?.[1]} — clicca per cambiarlo`}
                aria-label={`Colore di ${t.label}: ${TONI.find(([k]) => k === t.tono)?.[1]}. Cambia`}
                onClick={() => fai(() => gestioneApi.modificaTipo(t.key, { tono: TONI[(TONI.findIndex(([k]) => k === t.tono) + 1) % TONI.length][0] }))} />
        <input className="input gl-nome" value={label} maxLength={30} aria-label={`Nome del tipo ${t.label}`}
               title={t.key === "mentore" ? "Si legge come una frase: «Kelvin → Mentore di → Eric»" : "Clicca per rinominare: cambia il nome in tutte le mappe"}
               onChange={(e) => setLabel(e.target.value)} onBlur={rinomina}
               onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); if (e.key === "Escape") setLabel(t.label); }} />
        <span className={`chip ${usato ? "muted" : ""} gl-uso`} title={usato ? `Usato da ${uso}` : "Ancora nessun legame di questo tipo"}>{t.usati}</span>
        <span className="gl-azioni">
          <button className="btn ghost icon" type="button" disabled={busy || primo} title="Sposta su"
                  aria-label={`Sposta su ${t.label}`} onClick={() => fai(() => gestioneApi.modificaTipo(t.key, { sposta: -1 }))}>↑</button>
          <button className="btn ghost icon" type="button" disabled={busy || ultimo} title="Sposta giù"
                  aria-label={`Sposta giù ${t.label}`} onClick={() => fai(() => gestioneApi.modificaTipo(t.key, { sposta: 1 }))}>↓</button>
          <button className="btn ghost icon" type="button" disabled={busy} aria-pressed={t.nascosto}
                  aria-label={t.nascosto ? `Rendi di nuovo sceglibile ${t.label}` : `Nascondi ${t.label}`}
                  title={t.nascosto ? "Nascosto: clicca per rimetterlo fra le scelte" : "Nascondi: non si sceglie più per i legami nuovi, quelli che ci sono restano"}
                  onClick={() => fai(() => gestioneApi.modificaTipo(t.key, { nascosto: !t.nascosto }))}>
            {t.nascosto ? "◌" : "◉"}
          </button>
          {!t.base && (
            <button className="btn ghost icon danger" type="button" disabled={busy} title="Elimina questo tipo" aria-label={`Elimina ${t.label}`}
                    onClick={() => (usato ? setElimina((x) => !x) : fai(() => gestioneApi.eliminaTipo(t.key)))}>✕</button>
          )}
        </span>
      </div>
      {elimina && (
        <div className="gl-elimina">
          <span className="small">È usato da {uso}: spostali in</span>
          <select className="input" value={dove} onChange={(e) => setDove(e.target.value)} aria-label="Tipo in cui spostarli">
            {altri.map((x) => <option key={x.key} value={x.key}>{x.label}{x.nascosto ? " (nascosto)" : ""}</option>)}
          </select>
          <button className="btn danger" type="button" disabled={busy || !dove}
                  onClick={() => fai(() => gestioneApi.eliminaTipo(t.key, dove))}>Sposta ed elimina</button>
          <button className="btn ghost" type="button" onClick={() => setElimina(false)}>Annulla</button>
          <p className="hint">Se un legame diventa il doppione di un altro, si uniscono: la nota e il segreto passano a quello rimasto.</p>
        </div>
      )}
    </li>
  );
}
