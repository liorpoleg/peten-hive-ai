import Reveal from "reveal.js";

export const UpdatePlugin = () => ({
  id: "update",
  init: (deck: Reveal.Api) => {
    const element = deck.getRevealElement();
    if (!element) return;
    const reloadButton = document.querySelector("#slide-reload");
    if (!reloadButton) return;
    reloadButton.addEventListener("click", () => {
      const indicies = deck.getIndices();
      window.location.hash = `#${indicies.h}/${indicies.v}`;
      window.location.reload();
    });
  },
});
