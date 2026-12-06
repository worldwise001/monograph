import type { ReactNode } from "react";

import type { AsyncState } from "./useAsync";

/** Render `children(data)` once loaded; a loading line or the error message before that. */
export function Status<T>({ state, children }: { state: AsyncState<T>; children: (data: T) => ReactNode }) {
  if (state.error) return <p className="error">{state.error.message}</p>;
  if (state.data === undefined) return <p className="muted">Loading…</p>;
  return <>{children(state.data)}</>;
}
