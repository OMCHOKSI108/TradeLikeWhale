import { create } from 'zustand';

interface EngineState {
  isOnline: boolean;
  setOnline: (online: boolean) => void;
}

export const useEngineStore = create<EngineState>((set) => ({
  isOnline: false,
  setOnline: (online) => set({ isOnline: online }),
}));