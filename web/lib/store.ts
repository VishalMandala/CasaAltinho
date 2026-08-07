import { create } from "zustand";
import type { CasaData } from "@/lib/data";
import type { ViewMode, Villa } from "@/types/casa";

/** Lighting presets wired to design-reference.json -> lighting_setups. */
export type LightingKey = "day" | "goldenHour" | "dusk" | "night";

interface CasaState {
  data: CasaData | null;
  loading: boolean;
  error: string | null;

  mode: ViewMode;
  selectedId: string | null;
  hoveredId: string | null;
  rowFilter: string | null;
  showOnlyKnownSbua: boolean;
  showLowConfidencePlanting: boolean;

  /** mobile bottom-sheet expansion; ignored at md and up where the panel is always open */
  listOpen: boolean;
  controlsOpen: boolean;
  /** true while the WebGL context is lost; drives the recovery banner */
  contextLost: boolean;
  /** floor key currently shown in the villa detail panel */
  activeFloor: string | null;

  lighting: LightingKey;

  tourActive: boolean;
  tourIndex: number;

  setData: (d: CasaData) => void;
  setError: (e: string) => void;
  setMode: (m: ViewMode) => void;
  select: (id: string | null) => void;
  hover: (id: string | null) => void;
  setRowFilter: (r: string | null) => void;
  toggleKnownSbua: () => void;
  toggleLowConfidencePlanting: () => void;
  toggleList: () => void;
  toggleControls: () => void;
  setContextLost: (v: boolean) => void;
  setActiveFloor: (k: string | null) => void;
  setLighting: (l: LightingKey) => void;
  startTour: () => void;
  stopTour: () => void;
  nextShot: () => void;
  prevShot: () => void;
  setShot: (i: number) => void;
}

export const useCasa = create<CasaState>((set, get) => ({
  data: null,
  loading: true,
  error: null,

  mode: "masterplan",
  selectedId: null,
  hoveredId: null,
  rowFilter: null,
  showOnlyKnownSbua: false,
  showLowConfidencePlanting: true,
  listOpen: false,
  controlsOpen: false,
  contextLost: false,
  activeFloor: null,

  lighting: "day",

  tourActive: false,
  tourIndex: 0,

  setData: (d) => set({ data: d, loading: false, error: null }),
  setError: (e) => set({ error: e, loading: false }),
  setMode: (m) => set({ mode: m }),
  select: (id) =>
    set((s) => ({
      selectedId: id,
      tourActive: false,
      mode: id ? "villa" : s.mode === "villa" ? "masterplan" : s.mode,
      // on mobile, collapse the long unit list so the detail block is visible
      listOpen: id ? false : s.listOpen,
    })),
  hover: (id) => set({ hoveredId: id }),
  setRowFilter: (r) => set({ rowFilter: r }),
  toggleKnownSbua: () => set((s) => ({ showOnlyKnownSbua: !s.showOnlyKnownSbua })),
  toggleLowConfidencePlanting: () =>
    set((s) => ({ showLowConfidencePlanting: !s.showLowConfidencePlanting })),
  toggleList: () => set((s) => ({ listOpen: !s.listOpen, controlsOpen: false })),
  toggleControls: () => set((s) => ({ controlsOpen: !s.controlsOpen, listOpen: false })),
  setContextLost: (v) => set({ contextLost: v }),
  setActiveFloor: (k) => set({ activeFloor: k }),
  setLighting: (l) => set({ lighting: l }),

  startTour: () => set({ tourActive: true, tourIndex: 0, mode: "tour", selectedId: null }),
  stopTour: () => set({ tourActive: false, mode: "masterplan" }),
  nextShot: () => {
    const { data, tourIndex } = get();
    const n = data?.design.camera_shot_list.length ?? 0;
    if (n === 0) return;
    set({ tourIndex: (tourIndex + 1) % n });
  },
  prevShot: () => {
    const { data, tourIndex } = get();
    const n = data?.design.camera_shot_list.length ?? 0;
    if (n === 0) return;
    set({ tourIndex: (tourIndex - 1 + n) % n });
  },
  setShot: (i) => set({ tourIndex: i }),
}));

export function visibleVillas(
  villas: Villa[],
  rowFilter: string | null,
  onlyKnownSbua: boolean,
): Villa[] {
  return villas.filter(
    (v) => (rowFilter === null || v.row === rowFilter) && (!onlyKnownSbua || v.sbuaKnown),
  );
}

export function findVilla(villas: Villa[], id: string | null): Villa | null {
  if (!id) return null;
  return villas.find((v) => v.id === id) ?? null;
}
