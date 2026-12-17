import Reveal from "reveal.js";

export const StepsPlugin = () => ({
  id: "steps",
  init: (deck: Reveal.Api) => {
    const element = deck.getRevealElement();
    if (!element) return;
    const highlightElements = Array.from(element.querySelectorAll("pre"));
    highlightElements.forEach((pre) => {
      const index = pre.getAttribute("data-fragment-index");
      if (index) {
        const code = pre.querySelector("code");
        code?.setAttribute("data-fragment-index", index);
      }
    });
  },
});
