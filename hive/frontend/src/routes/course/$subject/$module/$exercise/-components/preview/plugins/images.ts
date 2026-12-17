import Reveal from "reveal.js";

import { isRelativeUrl } from "src/utils/isRelativeUrl";
import { parseErrorMessage } from "src/utils/parseErrorMessage";

export const Images = (
  downloadPreview: (src: string) => Promise<Blob>,
  setErrorMessage: (message: string) => void,
) => ({
  id: "images",
  init: async (deck: Reveal.Api) => {
    const element = deck.getRevealElement();
    if (!element) return;
    const images = element.querySelectorAll(".slides img, .slides video");
    return Promise.all(
      Array.from(images).map(async (img) => {
        const src = img.getAttribute("src");
        if (src && isRelativeUrl(src)) {
          const previewBlob = await downloadPreview(src).catch((error: unknown) => {
            setErrorMessage(parseErrorMessage(error));
          });
          if (previewBlob) {
            if (previewBlob.type == "image/svg+xml" && img.parentNode) {
              const svgData = await previewBlob.text();
              const div = document.createElement("div");
              div.innerHTML = svgData;

              const svgElement = div.querySelector("svg");

              if (svgElement) {
                svgElement.removeAttribute("height");
                svgElement.removeAttribute("width");

                Array.from(img.attributes)
                  .filter((attr) => attr.name != "src")
                  .forEach((attr) => {
                    svgElement.setAttribute(attr.name, attr.value);
                  });

                if (
                  !svgElement.getAttribute("height") &&
                  !svgElement.getAttribute("width")
                ) {
                  svgElement.setAttribute("width", "100%");
                }

                // Support inkscape layer names as fragments
                Array.from(svgElement.querySelectorAll("*")).forEach((child) => {
                  if (child.hasAttribute("inkscape:label")) {
                    // Get the value of the 'inkscape:label' attribute
                    const labelValue = child.getAttribute("inkscape:label");
                    if (labelValue) {
                      // Set the 'class' attribute to the value of 'inkscape:label'
                      child.setAttribute("class", labelValue);
                      // Iterate over the classes and check for index to set data-fragment-index
                      Array.from(child.classList).map((className) => {
                        const match = /index-(\d+)/.exec(className);
                        if (match) {
                          child.setAttribute("data-fragment-index", match[1]);
                        }
                      });
                    }
                  }
                });

                // Support embedded images
                Array.from(svgElement.querySelectorAll("image")).forEach(
                  async (img) => {
                    const src = img.getAttribute("xlink:href");
                    if (src) {
                      const svgImageBlob = await downloadPreview(src).catch(
                        (error: unknown) => {
                          setErrorMessage(parseErrorMessage(error));
                        },
                      );
                      if (svgImageBlob) {
                        img.setAttribute(
                          "xlink:href",
                          URL.createObjectURL(svgImageBlob),
                        );
                      }
                    }
                  },
                );
                img.parentNode.replaceChild(svgElement, img);
              }

              div.remove();
            } else {
              img.setAttribute("src", URL.createObjectURL(previewBlob));
            }
            deck.layout();
          }
        }
      }),
    );
  },
});
