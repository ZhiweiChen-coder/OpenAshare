"use client";

import { useEffect, useState } from "react";
import type { AuthChangeEvent, Session, User } from "@supabase/supabase-js";
import { createClient } from "@/utils/supabase/client";

export type SupabaseAuthSnapshot = {
  user: User | null;
  session: Session | null;
  error: string | null;
};

export function useAuthSnapshot() {
  const [snapshot, setSnapshot] = useState<SupabaseAuthSnapshot>();

  useEffect(() => {
    try {
      const { data } = createClient().auth.onAuthStateChange((_event: AuthChangeEvent, session: Session | null) => {
        setSnapshot({ user: session?.user ?? null, session, error: null });
      });
      return () => data.subscription.unsubscribe();
    } catch (error) {
      setSnapshot({ user: null, session: null, error: error instanceof Error ? error.message : null });
    }
  }, []);

  return snapshot;
}
