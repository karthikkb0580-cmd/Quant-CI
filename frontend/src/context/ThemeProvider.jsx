import { useEffect, useRef, useState } from "react";
import { ThemeContext } from "./ThemeContext";

function savedPreference() {
  try {
    const stored = localStorage.getItem("quantci-theme");
    return ["dark", "light", "system"].includes(stored) ? stored : "system";
  } catch {
    return "system";
  }
}

export default function ThemeProvider({ children }) {
  const [preference, setPreference] = useState(savedPreference);
  const [wipe, setWipe] = useState(null);
  const timers = useRef([]);
  const changing = useRef(false);
  useEffect(() => () => timers.current.forEach(clearTimeout), []);
  const [systemDark, setSystemDark] = useState(
    () => window.matchMedia("(prefers-color-scheme: dark)").matches,
  );
  const theme =
    preference === "system" ? (systemDark ? "dark" : "light") : preference;
  useEffect(() => {
    const query = window.matchMedia("(prefers-color-scheme: dark)");
    const change = (event) => setSystemDark(event.matches);
    query.addEventListener("change", change);
    return () => query.removeEventListener("change", change);
  }, []);
  useEffect(() => {
    document.documentElement.dataset.theme = theme;
    document
      .querySelector('meta[name="theme-color"]')
      ?.setAttribute("content", theme === "dark" ? "#202125" : "#fafafa");
  }, [theme]);
  function commit(value) {
    setPreference(value);
    try {
      localStorage.setItem("quantci-theme", value);
    } catch {
      return;
    }
  }
  function choose(value, origin) {
    if (changing.current || !["dark", "light", "system"].includes(value))
      return;
    if (
      !origin ||
      window.matchMedia("(prefers-reduced-motion: reduce)").matches
    ) {
      commit(value);
      return;
    }
    changing.current = true;
    const radius = Math.hypot(
      Math.max(origin.x, innerWidth - origin.x),
      Math.max(origin.y, innerHeight - origin.y),
    );
    setWipe({
      ...origin,
      scale: (radius / 50) * 1.6,
      dark: value === "dark",
      revealing: false,
    });
    timers.current = [
      setTimeout(() => {
        commit(value);
        setWipe((current) => current && { ...current, revealing: true });
      }, 460),
      setTimeout(() => {
        setWipe(null);
        changing.current = false;
        timers.current = [];
      }, 800),
    ];
  }
  return (
    <ThemeContext.Provider
      value={{ theme, preference, choose, transitioning: Boolean(wipe) }}
    >
      {children}
      {wipe && (
        <div
          className={`theme-wipe ${wipe.dark ? "ink-dark" : "ink-light"} ${wipe.revealing ? "ink-reveal" : ""}`}
          aria-hidden="true"
          style={{
            "--ink-x": `${wipe.x}px`,
            "--ink-y": `${wipe.y}px`,
            "--ink-scale": wipe.scale,
          }}
        >
          <div className="theme-ink">
            <i />
            <i />
            <i />
          </div>
        </div>
      )}
    </ThemeContext.Provider>
  );
}
