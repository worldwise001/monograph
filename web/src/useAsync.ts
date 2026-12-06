import { useCallback, useEffect, useState } from "react";

/** State of an async load: the latest data (kept while reloading), or the error that stopped it. */
export interface AsyncState<T> {
  data: T | undefined;
  error: Error | undefined;
  /** Run the load again (e.g. after a change). */
  reload: () => void;
}

/**
 * Run `load` when the component mounts and whenever `load` changes identity (wrap it in useCallback).
 * Results of superseded loads are ignored.
 */
export function useAsync<T>(load: () => Promise<T>): AsyncState<T> {
  const [data, setData] = useState<T>();
  const [error, setError] = useState<Error>();
  const [generation, setGeneration] = useState(0);

  useEffect(() => {
    let current = true;
    load().then(
      (value) => {
        if (!current) return;
        setData(value);
        setError(undefined);
      },
      (reason: unknown) => {
        if (!current) return;
        setError(reason instanceof Error ? reason : new Error(String(reason)));
      },
    );
    return () => {
      current = false;
    };
  }, [load, generation]);

  const reload = useCallback(() => {
    setGeneration((value) => value + 1);
  }, []);
  return { data, error, reload };
}
