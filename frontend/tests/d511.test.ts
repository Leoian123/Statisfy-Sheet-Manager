import { test } from "node:test";
import assert from "node:assert/strict";
import { combatEntries } from "../src/lib/register.ts";

test("D511: log_gioco si allinea dalla fine come log_at; le righe di prima non hanno ora del mondo", () => {
  const e = combatEntries({
    log: ["T1 · vecchia", "T1 · nuova A", "T2 · nuova B"],
    log_at: ["2026-12-08T10:00:00Z", "2026-12-08T10:01:00Z", "2026-12-08T10:05:00Z"],
    log_gioco: [3600, 7200],
  });
  const ore = e.map((x) => (x.kind === "combat" ? x.oraGioco : undefined));
  assert.deepEqual(ore, [null, 3600, 7200]);
});

test("D511: senza log_gioco nessuna ora del mondo; un segnaposto non salvato non è un'ora", () => {
  assert.deepEqual(combatEntries({ log: ["T1 · a"], log_at: ["2026-12-08T10:00:00Z"] })
    .map((x) => (x.kind === "combat" ? x.oraGioco : undefined)), [null]);
  assert.deepEqual(combatEntries({ log: ["T1 · a"], log_at: ["2026-12-08T10:00:00Z"], log_gioco: ["adesso"] })
    .map((x) => (x.kind === "combat" ? x.oraGioco : undefined)), [null]);
});

test("D511: log_gioco più lungo di log (log svuotato) non sposta le ore del mondo", () => {
  const e = combatEntries({ log: ["T1 · dopo"], log_at: ["x", "2026-12-08T11:00:00Z"], log_gioco: [10, 20] });
  assert.equal(e[0].kind === "combat" && e[0].oraGioco, 20);
});
