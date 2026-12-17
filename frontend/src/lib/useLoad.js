import { useCallback, useEffect, useRef, useState } from 'react';
import { errorText } from '../services/api';

/** Loads data for a page. Answers that arrive after a newer request are ignored. */
export function useLoad(fetcher, deps = []) {
  const [state, setState] = useState({ data: null, loading: true, error: '' });
  const latest = useRef(0);
  const run = useCallback(fetcher, deps);

  const reload = useCallback(async () => {
    const id = ++latest.current;
    setState((s) => ({ ...s, loading: true, error: '' }));
    try {
      const data = await run();
      if (id === latest.current) setState({ data, loading: false, error: '' });
    } catch (err) {
      if (id === latest.current) setState((s) => ({ ...s, loading: false, error: errorText(err) }));
    }
  }, [run]);

  useEffect(() => {
    reload();
    return () => { latest.current++; };
  }, [reload]);

  const setData = useCallback((change) => setState((s) => ({ ...s, data: typeof change === 'function' ? change(s.data) : change })), []);
  return { ...state, reload, setData };
}
