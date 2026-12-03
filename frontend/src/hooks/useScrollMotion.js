import { useEffect } from "react";

export default function useScrollMotion(root, onStep) {
  useEffect(() => {
    let cancelled = false;
    let media;
    const element = root.current;
    if (!element) return;
    const header = element.querySelector(".landing-header");
    const compactHeader = () =>
      header?.classList.toggle("nav-scrolled", window.scrollY > 30);
    compactHeader();
    window.addEventListener("scroll", compactHeader, { passive: true });
    Promise.all([import("gsap"), import("gsap/ScrollTrigger")])
      .then(([{ gsap }, { ScrollTrigger }]) => {
        if (cancelled || !root.current) return;
        gsap.registerPlugin(ScrollTrigger);
        media = gsap.matchMedia();
        media.add(
          "(prefers-reduced-motion: no-preference)",
          () => {
            const intro = gsap.timeline({ defaults: { ease: "power3.out" } });
            intro
              .from(".hero-grid", { opacity: 0, duration: 0.5 }, 0)
              .from(
                ".hero-visual",
                { opacity: 0, scale: 0.94, duration: 1 },
                0.3,
              )
              .from(
                ".hero-line > span",
                { yPercent: 110, duration: 0.8, stagger: 0.12 },
                0.4,
              )
              .from(
                ".hero-eyebrow, .hero-description",
                { opacity: 0, y: 12, duration: 0.6, stagger: 0.15 },
                0.65,
              )
              .from(
                ".hero-actions, .hero-github",
                { opacity: 0, y: 10, duration: 0.5, stagger: 0.1 },
                1,
              );
            element.querySelectorAll("[data-reveal]").forEach((node) =>
              gsap.from(node, {
                y: 22,
                opacity: 0,
                duration: 0.65,
                ease: "power2.out",
                scrollTrigger: {
                  trigger: node,
                  start: "top 94%",
                  once: true,
                },
                clearProps: "all",
              }),
            );
            gsap.fromTo(
              ".product-browser",
              { rotateX: 9, scale: 0.94, y: 40 },
              {
                rotateX: 0,
                scale: 1,
                y: 0,
                ease: "none",
                scrollTrigger: {
                  trigger: ".product-perspective",
                  start: "top 90%",
                  end: "center 55%",
                  scrub: 0.7,
                },
              },
            );
            gsap.from(".ordered-nodes span", {
              opacity: 0.15,
              x: -22,
              stagger: 0.08,
              scrollTrigger: {
                trigger: ".congestion-visual",
                start: "top 80%",
                end: "bottom 50%",
                scrub: 1,
              },
            });
            gsap.from(".closing-core", {
              opacity: 0.2,
              scale: 0.88,
              scrollTrigger: {
                trigger: ".closing-section",
                start: "top bottom",
                end: "center center",
                scrub: 1,
              },
            });
          },
          root,
        );
        media.add(
          "(min-width: 1100px) and (prefers-reduced-motion: no-preference)",
          () => {
            ScrollTrigger.create({
              trigger: ".workflow-section",
              start: "top top",
              end: "+=1300",
              pin: ".workflow-pin",
              anticipatePin: 1,
              onUpdate: (self) =>
                onStep(Math.min(4, Math.floor(self.progress * 5))),
            });
          },
          root,
        );
      })
      .catch(() => {});
    return () => {
      cancelled = true;
      media?.revert();
      window.removeEventListener("scroll", compactHeader);
    };
  }, [root, onStep]);
}
