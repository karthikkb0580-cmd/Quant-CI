import { useEffect } from "react";

export default function useScrollMotion(root, onStep) {
  useEffect(() => {
    let cancelled = false;
    let media;
    Promise.all([import("gsap"), import("gsap/ScrollTrigger")])
      .then(([{ gsap }, { ScrollTrigger }]) => {
        if (cancelled || !root.current) return;
        gsap.registerPlugin(ScrollTrigger);
        media = gsap.matchMedia();
        media.add(
          "(prefers-reduced-motion: no-preference)",
          () => {
            gsap.from(
              root.current.querySelectorAll(".hero-copy, .preview-stage"),
              {
                y: 16,
                opacity: 0,
                duration: 0.55,
                stagger: 0.12,
                ease: "power2.out",
                clearProps: "all",
              },
            );
            root.current
              .querySelectorAll(".process-step")
              .forEach((element, index) => {
                ScrollTrigger.create({
                  trigger: element,
                  start: "top center",
                  end: "bottom center",
                  onEnter: () => onStep(index),
                  onEnterBack: () => onStep(index),
                });
              });
          },
          root,
        );
      })
      .catch(() => {
        /* Content stays readable if the optional animation chunk cannot load. */
      });
    return () => {
      cancelled = true;
      media?.revert();
    };
  }, [root, onStep]);
}
