import Reveal from "reveal.js";

export const FlexPlugin = () => ({
  id: "flex",
  init: (deck: Reveal.Api) => {
    const element = deck.getRevealElement();
    if (!element) return;
    const sections = Array.from(element.querySelectorAll("section"));
    sections.forEach((section) => {
      const wrapperDiv = document.createElement("div");

      while (section.firstChild) {
        wrapperDiv.appendChild(section.firstChild);
      }
      section.appendChild(wrapperDiv);
    });
  },
});
