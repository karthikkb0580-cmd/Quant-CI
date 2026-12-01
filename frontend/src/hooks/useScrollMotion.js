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
            root.current
              .querySelectorAll("[data-reveal]")
              .forEach((element) => {
                gsap.from(element, {
                  opacity: 0,
                  y: 28,
                  duration: 0.7,
                  ease: "power2.out",
                  scrollTrigger: {
                    trigger: element,
                    start: "top 92%",
                    once: true,
                  },
                });
              });
            const art = root.current.querySelector(".hero-art");
            gsap.to(art, {
              y: -30,
              ease: "none",
              scrollTrigger: {
                trigger: ".hero",
                start: "top top",
                end: "bottom top",
                scrub: 1,
              },
            });
            root.current
              .querySelectorAll("[data-counter]")
              .forEach((element) => {
                const target = Number(element.dataset.counter);
                const counter = { value: 0 };
                gsap.to(counter, {
                  value: target,
                  duration: 1.4,
                  ease: "power2.out",
                  onUpdate: () => {
                    element.textContent = Math.round(
                      counter.value,
                    ).toLocaleString("en-US");
                  },
                  scrollTrigger: {
                    trigger: element,
                    start: "top 95%",
                    once: true,
                  },
                });
              });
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
            return () => {
              root.current
                ?.querySelectorAll("[data-counter]")
                .forEach((element) => {
                  element.textContent = Number(
                    element.dataset.counter,
                  ).toLocaleString("en-US");
                });
            };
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
