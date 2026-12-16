import { useCallback, useRef } from "react";

// Hidden "website" field + time-to-fill check; the backend drops bot submissions silently.
export const useSpamGuard = () => {
  const start = useRef(Date.now());
  const trap = useRef(null);
  const setTrap = useCallback((el) => {
    if (el) start.current = Date.now();
    trap.current = el;
  }, []);

  const honeypot = (
    <div aria-hidden="true" style={{ position: "absolute", left: "-10000px", width: 1, height: 1, overflow: "hidden" }}>
      <label>
        Website
        <input ref={setTrap} type="text" name="website" tabIndex={-1} autoComplete="off" defaultValue="" />
      </label>
    </div>
  );
  const guard = () => ({ website: trap.current?.value || "", elapsed_ms: Date.now() - start.current });
  return { honeypot, guard };
};
