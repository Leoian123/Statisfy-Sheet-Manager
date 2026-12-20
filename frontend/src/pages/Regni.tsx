/* I regni per il giocatore (passo 2 dei regni, D289–D326):
   - a sinistra il PG scelto (?pg=, altrimenti quello corrente): cittadinanza, regno di partenza, signore, possedimenti
     con la posizione, i luoghi che conosce (D595), dominio (statistiche, province, vassalli) e missioni del suo regno che conosce (D310); le
     organizzazioni hanno la loro pagina (D531);
   - a destra i regni del mondo (elenco con ricerca) e il dettaglio pubblico di quello scelto (D308).
   Righe compatte, il dettaglio al passaggio del mouse (title); le liste lunghe scorrono dentro il pannello (.scroll-y).
   Che cosa il giocatore sa lo decide il server: qui si leggono i suoi campi. */
import { useCallback, useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { errorText } from "../api/client";
import { regniPubbliciApi, type PgRegni, type RegnoPubblico } from "../api/regniPubblici";
import { useAppData } from "../auth/AppData";
import { useAuth } from "../auth/AuthContext";
import { Luoghi } from "../components/Luoghi";
import { InlineError, Loading, SysMsg } from "../components/Status";
import { Win } from "../components/Win";
import { useCurrentCharId } from "../layout/AppShell";
import { impostaGuardaCome, useGuardaCome } from "../lib/guardaCome";
import { n } from "../lib/format";
import { testoOrologio } from "../lib/missioni";
import {
  chiaveRegno, contaVassalli, dettaglioPossedimento, filtraRegni, idApribile, idDaQuery, regnoIgnoto, testoChi, testoMoneta,
  testoPosizione, testoQuote, testoRelazione, vassalliPiatti,
} from "../lib/regni";
import "../styles/regni.css";

export function Regni() {
  const { user } = useAuth();
  const { chars } = useAppData();
  const [params, setParams] = useSearchParams();
  const current = useCurrentCharId();
  const isMaster = user?.role === "master";
  const ownChars = useMemo(() => (chars ?? []).filter((c) => isMaster || c.owner_id === user?.id), [chars, isMaster, user?.id]);
  // D354 passo 5: il Master che «guarda come» un PG guarda con lui
  const guarda = useGuardaCome(isMaster);
  const pgId = guarda ?? idDaQuery(params.get("pg")) ?? current;

  const [regni, setRegni] = useState<RegnoPubblico[] | null>(null);
  const [regniErr, setRegniErr] = useState<string | null>(null);
  const [pg, setPg] = useState<PgRegni | null>(null);
  const [pgErr, setPgErr] = useState<string | null>(null);
  const [scelto, setScelto] = useState<number | null>(idDaQuery(params.get("regno")));
  const [q, setQ] = useState("");

  // D371, D373: si guarda con il PG scelto (le relazioni fra regni che conosce lui)
  const caricaRegni = useCallback(() => {
    setRegniErr(null);
    regniPubbliciApi.elenco(pgId).then(setRegni, (e) => { setRegni([]); setRegniErr(errorText(e)); });
  }, [pgId]);
  useEffect(caricaRegni, [caricaRegni]);

  useEffect(() => {
    if (pgId == null) { setPg(null); return; }
    let vivo = true;
    setPg(null);
    setPgErr(null);
    regniPubbliciApi.delPg(pgId).then((d) => { if (vivo) setPg(d); }, (e) => { if (vivo) setPgErr(errorText(e)); });
    return () => { vivo = false; };
  }, [pgId]);

  // senza una scelta, il regno di cui il PG è cittadino
  const regnoId = scelto ?? idApribile(pg?.cittadinanza);
  const regno = regnoId == null ? null : regni?.find((r) => r.id === regnoId) ?? null;
  const visibili = useMemo(() => filtraRegni(regni ?? [], q), [regni, q]);

  const scegliPg = (id: number) => {
    if (guarda != null) { impostaGuardaCome(id); return; }  // il Master guarda come un altro PG: vale ovunque
    const p = new URLSearchParams(params);
    p.set("pg", String(id));
    setParams(p, { replace: true });
  };
  const apriRegno = (id: number) => {
    setScelto(id);
    document.getElementById("rg-regno")?.scrollIntoView({ block: "nearest", behavior: "smooth" });
  };

  return (
    <div className="rg-root">
      <div className="rg-grid">
        <section className="rg-main" aria-label="Il personaggio e i regni">
          <Win title="Cittadinanza" gold right={ownChars.length > 1 ? (
            <label className="rg-pick">
              <span className="sh-sr">Personaggio</span>
              <select className="input" value={pgId ?? ""} onChange={(e) => scegliPg(Number(e.target.value))}>
                {pgId != null && !ownChars.some((c) => c.id === pgId) && <option value={pgId}>PG #{pgId}</option>}
                {ownChars.map((c) => <option key={c.id} value={c.id}>{c.name}{isMaster ? ` · ${c.owner_name}` : ""}</option>)}
              </select>
            </label>
          ) : undefined}>
            {pgId == null ? <SysMsg lines={["Non hai ancora un personaggio."]} /> : pgErr ? <InlineError message={pgErr} /> : !pg ? <Loading /> : (
              <PgTesta pg={pg} onRegno={apriRegno} />
            )}
          </Win>
          {pg && <>
            <Possedimenti pg={pg} />
            <Win title="I luoghi che conosce" right={<span className="chip muted xs" title="Ciò che ne vede, ne ha visto o gli hanno raccontato, com'era quel giorno (D595)">con la data</span>}>
              <Luoghi chi={{ tipo: "pg", id: pg.pg.id }} />
            </Win>
            <Dominio pg={pg} />
            <MissioniRegno pg={pg} />
          </>}
        </section>

        <aside className="rg-side" aria-label="I regni del mondo">
          <Win title="Regni del mondo" right={regni ? <span className="chip muted num">{regni.length}</span> : undefined}>
            <input className="input" type="search" value={q} onChange={(e) => setQ(e.target.value)} maxLength={60}
              placeholder="Cerca un regno…" aria-label="Cerca un regno (nome, governo, culto, moneta)" />
            <InlineError message={regniErr} />
            {regniErr && <div className="row"><button type="button" className="btn" onClick={caricaRegni}>Riprova</button></div>}
            {regni == null ? <Loading /> : visibili.length === 0 ? <p className="small muted">Nessun regno.</p> : (
              <ul className="rg-list rg-regni scroll-y">
                {visibili.map((r, i) => (
                  <li key={chiaveRegno(r, i)}>
                    {/* D489: un regno nascosto che il PG non conosce: un posto «????», senza nulla da aprire */}
                    {regnoIgnoto(r) ? (
                      <span className="rg-row muted" title="Un regno di cui il tuo personaggio non conosce l'esistenza">
                        <span className="rg-name">{r.nome}</span>
                      </span>
                    ) : (
                    <button type="button" className={`rg-row rg-btn${r.id === regnoId ? " on" : ""}`} aria-pressed={r.id === regnoId}
                      onClick={() => setScelto(r.id)}
                      title={[r.nome, r.forma_governo ? `Governo: ${r.forma_governo.nome}` : null, `Moneta: ${testoMoneta(r)}`,
                        r.culto ? `Culto: ${r.culto.nome}` : null].filter(Boolean).join("\n")}>
                      <span className="rg-name">{r.nome}</span>
                      {r.id === pg?.cittadinanza?.id && <span className="chip gold xs">tuo</span>}
                      <span className="xs muted rg-sub">{r.forma_governo?.nome ?? ""}</span>
                    </button>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </Win>
          <div id="rg-regno">
            {regno ? <RegnoDettaglio r={regno} onRegno={apriRegno} /> : regni && (
              <Win title="Regno"><p className="small muted">Scegli un regno dall'elenco per leggerne ciò che si sa.</p></Win>
            )}
          </div>
        </aside>
      </div>
    </div>
  );
}

/* ---------------------------------------------------------------- il PG */

function PgTesta({ pg, onRegno }: { pg: PgRegni; onRegno: (id: number) => void }) {
  const c = pg.cittadinanza;
  const cid = idApribile(c);
  return (
    <div className="rg-kvs">
      <div className="kv">
        <span className="label">Cittadino di</span>
        {c && cid == null ? <span className="v" title="Un regno di cui il tuo personaggio non conosce l'esistenza">{c.nome}</span>
          : c && cid != null ? (
          <button type="button" className="rg-link v" onClick={() => onRegno(cid)} title={c.archiviato ? "Il regno non c'è più (archiviato)" : `Apri ${c.nome}`}>
            {c.nome}{c.archiviato ? " (archiviato)" : ""}
          </button>
        ) : <span className="v muted" title="Il Master può dargli una cittadinanza">Nessun regno</span>}
      </div>
      <div className="kv" title="Da dove è partito alla creazione: un'indicazione, nessun bonus né malus">
        <span className="label">Partito da</span><span className="v">{(pg.regno_di_partenza ?? pg.luogo_di_partenza)?.nome ?? "—"}</span>
      </div>
      {pg.signore && (
        <div className="kv" title="Il PG è vassallo: i suoi possedimenti contano anche nel dominio del suo signore">
          <span className="label">Vassallo di</span><span className="v">{testoChi(pg.signore)}</span>
        </div>
      )}
    </div>
  );
}

function Possedimenti({ pg }: { pg: PgRegni }) {
  return (
    <Win title="Possedimenti" right={<span className="chip muted num">{pg.possedimenti.length}</span>}>
      {pg.possedimenti.length === 0 ? <p className="small muted">{pg.pg.nome} non tiene possedimenti.</p> : (
        <ul className="rg-list scroll-y">
          {pg.possedimenti.map((p) => (
            <li key={p.id} className="rg-row" title={dettaglioPossedimento(p)} tabIndex={0}>
              <span className="rg-name">{p.nome}</span>
              <span className="xs muted rg-sub">{p.tipo?.nome ?? ""}</span>
              <span className="xs muted rg-pos">{testoPosizione(p.posizione)}</span>
            </li>
          ))}
        </ul>
      )}
    </Win>
  );
}

function Dominio({ pg }: { pg: PgRegni }) {
  const d = pg.dominio;
  const vass = vassalliPiatti(d.vassalli);
  const province = [...d.province.con_nome.map((p) => ({ k: `n${p.id}`, t: p.nome, s: p.tipo, tip: `${p.nome} (${p.tipo})` })),
    ...d.province.emerse.map((p) => ({ k: `e${p.tipo_id}`, t: `${p.quante} × ${p.tipo}`, s: `da ${p.conta} ${p.da_tipo}`,
      tip: `Ogni ${p.soglia} ${p.da_tipo} fanno una ${p.tipo}` }))];
  const vuoto = !d.statistiche.length && !province.length && !vass.length;
  return (
    <Win title="Dominio" right={vass.length ? <span className="chip muted num" title="Vassalli lungo la catena">{contaVassalli(d.vassalli)} vassalli</span> : undefined}>
      {vuoto ? <p className="small muted">Nessun dominio: né possedimenti né vassalli.</p> : <>
        {d.statistiche.length > 0 && (
          <ul className="rg-list rg-stats">
            {d.statistiche.map((s) => (
              <li key={s.misura_id} className="rg-row" title={`${s.nome}: ${n(s.valore)}\nDai possedimenti: ${n(s.base)}`}>
                <span className="rg-name">{s.nome}</span><b className="num">{n(s.valore)}</b>
              </li>
            ))}
          </ul>
        )}
        {province.length > 0 && <div className="stack">
          <span className="label">Province</span>
          <ul className="rg-list">
            {province.map((p) => <li key={p.k} className="rg-row" title={p.tip}><span className="rg-name">{p.t}</span><span className="xs muted rg-sub">{p.s}</span></li>)}
          </ul>
        </div>}
        {vass.length > 0 && <div className="stack">
          <span className="label">Vassalli</span>
          <ul className="rg-list scroll-y">
            {vass.map(([v, liv]) => (
              <li key={v.vassallaggio_id} className="rg-row" style={{ paddingLeft: `${8 + liv * 14}px` }}
                title={`${testoChi(v.titolare)}: ${v.possedimenti} possedimenti${v.vassalli.length ? `, ${contaVassalli(v.vassalli)} vassalli sotto di lui` : ""}`}>
                <span className="rg-name">{liv > 0 ? "↳ " : ""}{testoChi(v.titolare)}</span>
                <span className="xs muted num">{v.possedimenti}</span>
              </li>
            ))}
          </ul>
        </div>}
      </>}
    </Win>
  );
}

function MissioniRegno({ pg }: { pg: PgRegni }) {
  if (!pg.cittadinanza) return null;
  return (
    <Win title={`Missioni di ${pg.cittadinanza.nome}`} right={<span className="chip muted num">{pg.missioni.length}</span>}>
      {pg.missioni.length === 0 ? <p className="small muted">Nessuna missione del regno nota a {pg.pg.nome}.</p> : (
        <ul className="rg-list scroll-y">
          {pg.missioni.map((m) => (
            <li key={m.id} className="rg-row" tabIndex={0}
              title={[m.titolo, m.rarita_nome ? `Rarità: ${m.rarita_nome}` : null, m.livello_consigliato != null ? `Livello consigliato: ${m.livello_consigliato}` : null,
                m.descrizione || null].filter(Boolean).join("\n")}>
              <span className="rg-name">{m.titolo}</span>
              <span className={`chip xs${m.in_corso ? " gold" : " muted"}`}>{m.in_corso ? "in corso" : "chiusa"}</span>
            </li>
          ))}
        </ul>
      )}
    </Win>
  );
}

/* ---------------------------------------------------------------- un regno (D308) */

function RegnoDettaglio({ r, onRegno }: { r: RegnoPubblico; onRegno: (id: number) => void }) {
  return (
    <Win title={r.nome} gold>
      {r.descrizione && <p className="small rg-text" title={r.descrizione}>{r.descrizione}</p>}
      <div className="rg-kvs">
        <div className="kv"><span className="label">Governo</span><span className="v">{r.forma_governo?.nome ?? "—"}</span></div>
        <div className="kv" title={r.culti.length > 1 ? `Culti: ${testoQuote(r.culti)}` : undefined}>
          <span className="label">Culto</span><span className="v">{r.culto?.nome ?? (r.culti.length ? "Nessuno maggioritario" : "—")}</span>
        </div>
        <div className="kv" title={!r.baratto && !r.moneta_definita ? "Il regno non ha una moneta sua: vale la moneta di conto della campagna" : undefined}>
          <span className="label">Moneta</span><span className="v">{testoMoneta(r)}</span>
        </div>
        <div className="kv" title={`Popoli: ${testoQuote(r.popoli)}`}>
          <span className="label">Popoli</span><span className="v rg-ell">{testoQuote(r.popoli)}</span>
        </div>
      </div>
      {r.opportunita && <details className="rg-opp"><summary className="small">Opportunità</summary><p className="small rg-text">{r.opportunita}</p></details>}
      <div className="stack">
        <span className="label">Chi governa</span>
        {r.seggi.length === 0 ? <p className="small muted">Nessun seggio.</p> : (
          <ul className="rg-list scroll-y rg-seggi">
            {r.seggi.map((s) => (
              <li key={s.id} className="rg-row" title={`${s.nome}: ${s.occupante ? testoChi(s.occupante) : "seggio vuoto"}`}>
                <span className="rg-name">{s.nome}</span>
                <span className={`xs rg-sub${s.occupante ? "" : " muted"}`}>{s.occupante?.nome ?? "vuoto"}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
      {r.relazioni.length > 0 && <div className="stack">
        <span className="label">Relazioni</span>
        <ul className="rg-list">
          {r.relazioni.map((x) => {
            const altro = x.regno?.id === r.id ? x.altro : x.regno;
            const aid = idApribile(altro);
            return (
              <li key={x.id} className="rg-row" title={`${testoRelazione(x, r.id)}\nDal ${testoOrologio(x.dall_ora)}`}>
                {aid != null ? <button type="button" className="rg-link rg-name" onClick={() => onRegno(aid)}>{testoRelazione(x, r.id)}</button>
                  : <span className="rg-name">{testoRelazione(x, r.id)}</span>}
              </li>
            );
          })}
        </ul>
      </div>}
    </Win>
  );
}
