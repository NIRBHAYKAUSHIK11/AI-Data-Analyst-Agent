"use client";

import { create } from "zustand";
import { persist } from "zustand/middleware";

type User = { id: string; email: string; full_name?: string; role: string };

interface AuthState {
  token: string | null;
  user: User | null;
  setAuth: (token: string, user: User) => void;
  logout: () => void;
}

export const useAuth = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      setAuth: (token, user) => set({ token, user }),
      logout: () => set({ token: null, user: null }),
    }),
    { name: "analyst-auth" },
  ),
);

interface ChatState {
  currentConversationId: string | null;
  setConversationId: (id: string | null) => void;
}

export const useChat = create<ChatState>((set) => ({
  currentConversationId: null,
  setConversationId: (id) => set({ currentConversationId: id }),
}));
