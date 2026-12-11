/* Scelta con ricerca (studio sull'inserimento, piano A): sostituisce un menu a tendina lungo. Si scrive per cercare
   fra nomi e altri nomi, le frecce scorrono, Invio sceglie, Esc chiude. Con `crea` l'ultima riga propone
   «+ Crea "<testo>"»: la voce la crea il server (il chiamante la manda), poi diventa la scelta. Il menu sta nel flusso
   della pagina, sotto il campo (niente pannelli sovrapposti tagliati dagli elenchi che scorrono), e scorre dentro sé.
   Le funzioni pure sono in lib/scelta.ts. */
import { useEffect, useId, useMemo, useRef, useState, type KeyboardEvent } from "react";
import { errorText } from "../api/client";
import { filtraOpzioni, nomeDaCreare, opzioneEsatta, passo, type Opzione } from "../lib/scelta";

export type { Opzione };

/** Creazione al volo: `etichetta` dice che cosa nasce («+ Crea il titolo "Eroe"»), `fai` lo crea e risponde con il
 *  `value` della voce nuova (undefined = non creata: l'errore lo mostra chi chiama, oppure lo lancia). `gruppo` =
 *  il gruppo delle opzioni con cui confrontare il nome (un nome già usato in un altro gruppo si può creare). */
export interface Crea { etichetta?: (testo: string) => string; fai: (testo: string) => Promise<string | undefined>; gruppo?: string }

export function SceltaRicerca({ opzioni, value, onChange, label, placeholder = "Scegli…", vuota, disabled, crea, className = "", title, id }: {
  opzioni: Opzione[]; value: string; onChange: (v: string) => void; label: string; placeholder?: string;
  /** la scelta vuota («Nessuno», «senza rango»…): value "" */
  vuota?: string; disabled?: boolean;
  /** ciò che un nome nuovo può creare: un tipo di voce, oppure più d'uno (una riga «+ Crea» per tipo) */
  crea?: Crea | Crea[]; className?: string; title?: string; id?: string;
}) {
  const [aperto, setAperto] = useState(false);
  const [testo, setTesto] = useState("");
  const [luce, setLuce] = useState(-1);
  const [creando, setCreando] = useState(false);
  const [errore, setErrore] = useState<string | null>(null);
  /** la voce appena creata, finché le opzioni del chiamante non la portano */
  const [nata, setNata] = useState<{ value: string; nome: string } | null>(null);
  const input = useRef<HTMLInputElement>(null);
  const lista = useId();

  const scelta = opzioni.find((o) => o.value === value) ?? (nata && nata.value === value ? { value, nome: nata.nome } : undefined);
  const visibili = useMemo(() => filtraOpzioni(opzioni, testo), [opzioni, testo]);
  const nuovi = creando || !crea ? [] : [crea].flat().flatMap((c) => {
    const nome = nomeDaCreare(opzioni, testo, c.gruppo);
    return nome ? [{ k: "crea" as const, nome, c }] : [];
  });
  const righe: ({ k: "vuota" } | { k: "o"; o: Opzione } | { k: "crea"; nome: string; c: Crea })[] = [
    ...(vuota != null && !testo.trim() ? [{ k: "vuota" as const }] : []),
    ...visibili.map((o) => ({ k: "o" as const, o })),
    ...nuovi,
  ];

  function chiudi() { setAperto(false); setTesto(""); setLuce(-1); }
  // il menu sta nel flusso: se sparisse mentre si preme un pulsante più sotto, il pulsante si sposterebbe sotto il dito
  const premuto = useRef(false);
  const scelto = useRef(false);  // il fuoco se ne va perché si è appena scelto
  useEffect(() => {
    if (!aperto) return;
    const giu = () => { premuto.current = true; };
    const su = () => { premuto.current = false; };
    window.addEventListener("pointerdown", giu, true);
    for (const e of ["pointerup", "pointercancel"]) window.addEventListener(e, su, true);
    return () => {
      premuto.current = false;
      window.removeEventListener("pointerdown", giu, true);
      for (const e of ["pointerup", "pointercancel"]) window.removeEventListener(e, su, true);
    };
  }, [aperto]);
  /** Si esce dal campo senza scegliere: un nome scritto per intero vale come scelta, ogni altro testo lo si dice. */
  function esci() {
    const t = scelto.current ? "" : testo.trim();
    if (t && !creando) {
      const o = opzioneEsatta(opzioni, t);
      if (o) { if (o.value !== value) onChange(o.value); }
      else setErrore(`«${t}» non è stato scelto: scegli una riga dell'elenco.`);
    }
    if (!premuto.current) { chiudi(); return; }
    const poi = () => window.setTimeout(() => { if (document.activeElement !== input.current) chiudi(); });
    for (const e of ["pointerup", "pointercancel"]) window.addEventListener(e, poi, { once: true });
  }
  function scegli(v: string) { scelto.current = true; onChange(v); chiudi(); input.current?.blur(); scelto.current = false; }
  async function creaOra(nome: string, c: Crea) {
    setCreando(true); setErrore(null);
    try {
      const v = await c.fai(nome);
      if (v != null) { setNata({ value: v, nome }); scegli(v); }
    } catch (e) {
      setErrore(errorText(e));
    } finally {
      setCreando(false);
    }
  }
  function attiva(i: number) {
    const r = righe[i];
    if (!r) return;
    if (r.k === "vuota") scegli("");
    else if (r.k === "o") scegli(r.o.value);
    else void creaOra(r.nome, r.c);
  }
  function tasti(e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      setAperto(true);
      setLuce((x) => passo(x, righe.length, e.key === "ArrowDown" ? 1 : -1));
    } else if (e.key === "Enter") {
      if (!aperto) return;
      e.preventDefault();  // dentro un modulo: Invio sceglie, non salva
      attiva(luce >= 0 ? luce : righe.findIndex((r) => r.k !== "vuota"));
    } else if (e.key === "Escape") {
      if (aperto) { e.preventDefault(); e.stopPropagation(); chiudi(); }
    }
  }

  const mostrato = aperto ? testo : scelta?.nome ?? "";
  return (
    <div className={`sr ${className}`} title={title ?? scelta?.dettaglio}>
      <input ref={input} id={id} className="input sr-campo" type="text" role="combobox" aria-label={label} aria-expanded={aperto}
             aria-controls={lista} aria-autocomplete="list" autoComplete="off" disabled={disabled || creando}
             placeholder={scelta ? scelta.nome : vuota && !value ? vuota : placeholder} value={mostrato}
             onFocus={() => { setAperto(true); setErrore(null); }}
             onBlur={esci}
             onChange={(e) => { setTesto(e.target.value); setAperto(true); setLuce(-1); }}
             onKeyDown={tasti} />
      {aperto && righe.length > 0 && (
        <ul id={lista} role="listbox" className="sr-menu scroll-y" aria-label={label}>
          {righe.map((r, i) => {
            const prima = r.k === "o" ? visibili[visibili.indexOf(r.o) - 1] : undefined;
            const testa = r.k === "o" && r.o.gruppo && (!prima || prima.gruppo !== r.o.gruppo) ? r.o.gruppo : null;
            const sel = r.k === "o" ? r.o.value === value : r.k === "vuota" ? !value : false;
            return (
              <li key={r.k === "o" ? `o${r.o.value}` : r.k === "crea" ? `crea${i}` : r.k} role="presentation">
                {testa && <div className="sr-gruppo xs muted" role="presentation">{testa}</div>}
                <div role="option" aria-selected={sel} className={`sr-riga${i === luce ? " luce" : ""}${sel ? " scelta" : ""}${r.k === "crea" ? " sr-crea" : ""}`}
                     title={r.k === "o" ? r.o.dettaglio ?? (r.o.alias?.length ? `Altri nomi: ${r.o.alias.join(", ")}` : undefined) : undefined}
                     onMouseDown={(e) => e.preventDefault()}  // il campo non perde il fuoco prima del clic
                     onMouseEnter={() => setLuce(i)} onClick={() => attiva(i)}>
                  {r.k === "vuota" ? <span className="muted">{vuota}</span>
                    : r.k === "o" ? r.o.nome
                    : (r.c.etichetta ? r.c.etichetta(r.nome) : `+ Crea «${r.nome}»`)}
                </div>
              </li>
            );
          })}
        </ul>
      )}
      {aperto && righe.length === 0 && <p className="sr-vuoto xs muted">Nessuna voce corrisponde.</p>}
      {errore && <p className="sr-vuoto xs bad" role="alert">{errore}</p>}
    </div>
  );
}
