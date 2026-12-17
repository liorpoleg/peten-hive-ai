import renderMathInElement from "katex/dist/contrib/auto-render";
import Reveal from "reveal.js";

import "katex/dist/katex.min.css";
export const MathPlugin = () => ({
  id: "math",
  init: (deck: Reveal.Api) => {
    deck.on("ready", () => {
      const element = deck.getSlidesElement();
      if (element) {
        renderMathInElement(element, {
          delimiters: [
            { left: "$$", right: "$$", display: true }, // Note: $$ has to come before $
            { left: "$", right: "$", display: false },
            { left: "\\(", right: "\\)", display: false },
            { left: "\\[", right: "\\]", display: true },
          ],
          ignoredTags: ["script", "noscript", "style", "textarea", "pre"],
        });
        deck.layout();
      }
    });
  },
});
