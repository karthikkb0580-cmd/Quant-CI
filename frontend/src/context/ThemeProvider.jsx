import { useEffect, useState } from "react";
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
      ?.setAttribute("content", theme === "dark" ? "#050507" : "#fafafa");
  }, [theme]);
  function choose(value) {
    setPreference(value);
    try {
      localStorage.setItem("quantci-theme", value);
    } catch {
      return;
    }
  }
  return (
    <ThemeContext.Provider value={{ theme, preference, choose }}>
      {children}
    </ThemeContext.Provider>
  );
}
