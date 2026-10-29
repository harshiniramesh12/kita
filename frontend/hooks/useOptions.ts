"use client";

import { useCallback, useEffect, useState } from "react";
import { errorMessage, optionsApi } from "@/lib/api";
import type { Options } from "@/types";

let cached: Options | null = null;

export function useOptions() {
  const [options, setOptions] = useState<Options | null>(cached);
  const [error, setError] = useState<string | null>(null);

  /** Reload options; `refresh` asks the backend to re-discover models from the providers. */
  const reload = useCallback(async (refresh = false) => {
    try {
      cached = await optionsApi.get(refresh);
      setOptions(cached);
      setError(null);
    } catch (err) {
      setError(errorMessage(err));
    }
  }, []);

  useEffect(() => {
    if (!cached) void reload();
  }, [reload]);

  return { options, error, reload };
}
