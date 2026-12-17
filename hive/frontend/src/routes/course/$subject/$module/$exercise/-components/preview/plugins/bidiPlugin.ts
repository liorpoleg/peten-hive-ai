import Reveal from "reveal.js";

export const BidiPlugin = () => ({
  id: "bidi",
  init: (deck: Reveal.Api) => {
    const element = deck.getRevealElement();
    if (!element) return;
    const textElements = element.querySelectorAll(
      "p, h1, h2, h3, h4, h5, h6, span, div, a, li, blockquote",
    );
    Array.from(textElements).map((el) => {
      if (!el.getAttribute("dir")) {
        el.setAttribute("dir", "auto");
      }
    });
  },
});
