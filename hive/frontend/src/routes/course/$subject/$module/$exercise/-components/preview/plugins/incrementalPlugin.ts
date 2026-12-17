import Reveal from "reveal.js";

export const incrementalPlugin = () => ({
  id: "incremental",
  init: (deck: Reveal.Api) => {
    const element = deck.getRevealElement();
    if (!element) return;
    const fragmentElements = Array.from(element.querySelectorAll(".fragment"));
    fragmentElements.forEach((fragment) => {
      const incremental = fragment.getAttribute("data-incremental");
      if (incremental !== null) {
        fragment.classList.remove("fragment");
        Array.from(fragment.children).forEach((child) => {
          child.classList.add("fragment");
        });
      }
    });
  },
});
