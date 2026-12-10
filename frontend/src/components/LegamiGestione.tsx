// Finestra del Master «Mappa dei legami» (area Master → Sessioni e regole): le piccole regole della mappa senza
// toccare il codice. Tipi di legame (voci del catalogo, D519: nome, colore, ordine, nascosti), chi vede i legami nuovi e
// cosa aspetta il Master nella mappa. Ogni risposta del server è lo stato intero: si sostituisce e basta.
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { errorText } from "../api/client";
import { gestioneApi, type Impostazioni, type TipoGestito, type Tono } from "../api/legami";
import { TONO_VAR } from "../lib/legami";
import { useBusy } from "../lib/useCharacter";
import { InlineError, Loading } from "./Status";
import { Win } from "./Win";
import { useToast } from "./Toast";
import "../styles/gestione-legami.css";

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
    if (await fai(() => gestioneApi.nuovoTipo({ nome: nome.trim(), tono }))) setNome("");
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

      <p className="hint">Un legame lo vedono solo chi l'ha scritto e tu: a un personaggio lo riveli dalla mappa, legame per legame.</p>

      <div className="gl-tipi-h">
        <span className="label">Tipi di legame</span>
        <span className="small muted">{st.tipi.filter((t) => !t.archiviata).length} disponibili</span>
      </div>
      <ul className="gl-tipi scroll-y" style={{ "--scroll-max": "min(50vh, 420px)" } as React.CSSProperties}>
        {st.tipi.map((t, i) => (
          <TipoRiga key={t.id} t={t} tutti={st.tipi} toni={st.toni} primo={i === 0} ultimo={i === st.tipi.length - 1} busy={busy} fai={fai} />
        ))}
      </ul>

      <form className="gl-nuovo" onSubmit={aggiungi}>
        <input className="input" value={nome} maxLength={30} onChange={(e) => setNome(e.target.value)}
               placeholder="Tipo nuovo, es. «Patto di sangue»" aria-label="Nome del tipo nuovo" />
        <select className="input gl-tono" value={tono} onChange={(e) => setTono(e.target.value as Tono)}
                style={{ color: TONO_VAR[tono] }} aria-label="Colore della freccia">
          {st.toni.map((x) => <option key={x.tono} value={x.tono}>{x.nome}</option>)}
        </select>
        <button className="btn primary" type="submit" disabled={busy || !nome.trim()}>Aggiungi</button>
      </form>
      <InlineError message={error} />
    </Win>
  );
}

function TipoRiga({ t, tutti, toni, primo, ultimo, busy, fai }: {
  t: TipoGestito; tutti: TipoGestito[]; toni: Impostazioni["toni"]; primo: boolean; ultimo: boolean; busy: boolean;
  fai: (fn: () => Promise<Impostazioni>) => Promise<Impostazioni | undefined>;
}) {
  const [label, setLabel] = useState(t.nome);
  const toast = useToast();
  const [elimina, setElimina] = useState(false);
  // D519: i legami si spostano solo in un tipo sceglibile (non archiviato)
  const altri = tutti.filter((x) => x.id !== t.id && !x.archiviata);
  const [dove, setDove] = useState<number | null>(altri.find((x) => x.tono === t.tono)?.id ?? altri[0]?.id ?? null);
  useEffect(() => setLabel(t.nome), [t.nome]);
  const usato = t.usati + t.segreti;
  const iTono = toni.findIndex((x) => x.tono === t.tono);
  const nomeTono = toni[iTono]?.nome ?? t.tono;

  function rinomina() {
    const v = label.trim();
    if (!v || v === t.nome) { setLabel(t.nome); return; }
    fai(() => gestioneApi.modificaTipo(t.id, { nome: v })).then((r) => { if (!r) setLabel(t.nome); else toast("LEGAMI", [`Tipo «${t.nome}» → «${v}».`]); });
  }

  const uso = `${legami(t.usati)}${t.segreti ? ` · ${t.segreti} segreti` : ""}`;
  return (
    <li className={`gl-tipo${t.archiviata ? " nascosto" : ""}`}>
      <div className="gl-tipo-r">
        <button className="gl-pallino" type="button" disabled={busy} style={{ background: TONO_VAR[t.tono] }}
                title={`Colore: ${nomeTono} — clicca per cambiarlo`}
                aria-label={`Colore di ${t.nome}: ${nomeTono}. Cambia`}
                onClick={() => fai(() => gestioneApi.modificaTipo(t.id, { tono: toni[(iTono + 1) % toni.length].tono }))} />
        <input className="input gl-nome" value={label} maxLength={30} aria-label={`Nome del tipo ${t.nome}`}
               title="Clicca per rinominare: cambia il nome in tutte le mappe. Si legge come una frase: «Kelvin → nome → Eric»"
               onChange={(e) => setLabel(e.target.value)} onBlur={rinomina}
               onKeyDown={(e) => { if (e.key === "Enter") (e.target as HTMLInputElement).blur(); if (e.key === "Escape") setLabel(t.nome); }} />
        <span className={`chip ${usato ? "muted" : ""} gl-uso`} title={usato ? `Usato da ${uso}` : "Ancora nessun legame di questo tipo"}>{t.usati}</span>
        <span className="gl-azioni">
          <button className="btn ghost icon" type="button" disabled={busy || primo} title="Sposta su"
                  aria-label={`Sposta su ${t.nome}`} onClick={() => fai(() => gestioneApi.modificaTipo(t.id, { sposta: -1 }))}>↑</button>
          <button className="btn ghost icon" type="button" disabled={busy || ultimo} title="Sposta giù"
                  aria-label={`Sposta giù ${t.nome}`} onClick={() => fai(() => gestioneApi.modificaTipo(t.id, { sposta: 1 }))}>↓</button>
          <button className="btn ghost icon" type="button" disabled={busy} aria-pressed={t.archiviata}
                  aria-label={t.archiviata ? `Rendi di nuovo sceglibile ${t.nome}` : `Nascondi ${t.nome}`}
                  title={t.archiviata ? "Nascosto: clicca per rimetterlo fra le scelte" : "Nascondi: non si sceglie più per i legami nuovi, quelli che ci sono restano"}
                  onClick={() => fai(() => gestioneApi.modificaTipo(t.id, { archiviata: !t.archiviata }))}>
            {t.archiviata ? "◌" : "◉"}
          </button>
          {usato > 0 && (
            <button className="btn ghost icon danger" type="button" disabled={busy || !altri.length}
                    title="Unisci a un altro tipo: i suoi legami passano all'altro, questo si nasconde" aria-label={`Unisci ${t.nome} a un altro tipo`}
                    onClick={() => setElimina((x) => !x)}>⇄</button>
          )}
        </span>
      </div>
      {elimina && (
        <div className="gl-elimina">
          <span className="small">È usato da {uso}: spostali in</span>
          <select className="input" value={dove ?? ""} onChange={(e) => setDove(Number(e.target.value))} aria-label="Tipo in cui spostarli">
            {altri.map((x) => <option key={x.id} value={x.id}>{x.nome}</option>)}
          </select>
          <button className="btn danger" type="button" disabled={busy || dove == null}
                  onClick={() => dove != null && fai(() => gestioneApi.eliminaTipo(t.id, dove)).then((r) => { if (r) setElimina(false); })}>Sposta e unisci</button>
          <button className="btn ghost" type="button" onClick={() => setElimina(false)}>Annulla</button>
          <p className="hint">Se un legame diventa il doppione di un altro, si uniscono: la nota e il segreto passano a quello rimasto.</p>
        </div>
      )}
    </li>
  );
}
