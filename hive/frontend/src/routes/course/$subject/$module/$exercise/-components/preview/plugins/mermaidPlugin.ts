import mermaid from "mermaid";
import Reveal from "reveal.js";

export const Mermaid = (isDark: boolean) => ({
  id: "mermaid",
  init: (deck: Reveal.Api) => {
    const element = deck.getRevealElement();
    if (!element) return;
    const preElements = element.querySelectorAll("pre code.mermaid");
    Array.from(preElements).map((el) => {
      const parent = el.parentElement;
      if (!parent) return;
      const div = document.createElement("div");
      Array.from(parent.attributes).forEach((attr) => {
        div.setAttribute(attr.name, attr.value);
      });
      div.classList.add("mermaid");
      div.innerHTML = el.innerHTML;
      parent.replaceWith(div);
    });
    mermaid.initialize({
      startOnLoad: false,
      theme: isDark ? "dark" : "forest",
    });

    const handler = () => {
      const slide = deck.getCurrentSlide();
      mermaid
        .run({
          nodes: slide.querySelectorAll(".mermaid"),
        })
        .then(() => {
          deck.layout();
        })
        .catch((e: unknown) => {
          console.error(e);
        });
    };

    deck.on("ready", handler);
    deck.on("slidechanged", handler);
  },
});
