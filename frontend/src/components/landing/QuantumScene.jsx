import { useEffect, useRef, useState } from "react";
import QuantumCore from "./QuantumCore";

export default function QuantumScene() {
  const host = useRef(null);
  const [ready, setReady] = useState(false);
  useEffect(() => {
    let cancelled = false;
    let dispose;
    import("./quantumSceneEngine")
      .then(({ createQuantumScene }) => {
        if (cancelled || !host.current) return;
        dispose = createQuantumScene(host.current, () => setReady(false));
        if (dispose) setReady(true);
      })
      .catch(() => {});
    return () => {
      cancelled = true;
      dispose?.();
    };
  }, []);
  return (
    <figure
      className={`quantum-scene ${ready ? "scene-ready" : "scene-fallback"}`}
      aria-label="Illustrative three-dimensional quantum processor"
    >
      <div ref={host} className="scene-canvas" aria-hidden="true" />
      {!ready && (
        <div className="scene-static">
          <QuantumCore />
        </div>
      )}
      <figcaption className="sr-only">Illustrative 3D processor</figcaption>
    </figure>
  );
}
