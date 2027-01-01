import { create } from "zustand";
import { emptyDb, normalizeDb } from "./defaults.ts";
import type { StudioDB } from "./types.ts";

const KEY = "simulation-studio.v1";

type StudioState = {
  db: StudioDB;
  ready: boolean;
  hydrate: () => void;
  setDb: (db: StudioDB) => void;
  update: (fn: (db: StudioDB) => StudioDB) => void;
};

export const useStudio = create<StudioState>((set, get) => ({
  db: emptyDb(),
  ready: false,
  hydrate: () => {
    if (get().ready) return;
    try {
      const raw = localStorage.getItem(KEY);
      if (raw) {
        const parsed = JSON.parse(raw) as StudioDB;
        if (parsed?.version === 1 && Array.isArray(parsed.projects)) {
          set({ db: normalizeDb(parsed), ready: true });
          return;
        }
      }
    } catch {
      /* corrupt local records are ignored, not presented as a successful restore */
    }
    set({ ready: true });
  },
  setDb: (db) => {
    const next = normalizeDb(db);
    localStorage.setItem(KEY, JSON.stringify(next));
    set({ db: next });
  },
  update: (fn) => {
    get().setDb(fn(get().db));
  },
}));
