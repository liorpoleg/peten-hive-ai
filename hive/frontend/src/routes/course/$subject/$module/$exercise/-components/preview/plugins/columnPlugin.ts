import Reveal from "reveal.js";

const replaceColumnElement = (element: Element) => {
  const div = document.createElement("div");

  // Copy over all attributes from the original element
  Array.from(element.attributes).forEach((attr) => {
    div.setAttribute(attr.name, attr.value);
  });

  // Copy over the inner content (HTML or text)
  div.innerHTML = element.innerHTML;

  // Mark it as a column
  div.classList.add("column");
  // Replace the original element with the new element in the DOM
  element.parentNode?.replaceChild(div, element);
};

export const ColumnPlugin = () => ({
  id: "columns",
  init: (deck: Reveal.Api) => {
    const element = deck.getRevealElement();
    if (!element) return;
    const slides = Array.from(element.querySelectorAll("section"));
    slides.forEach((slide) => {
      const allElements = Array.from(slide.children);

      let wrapper: HTMLDivElement | null = null;

      allElements.forEach((element) => {
        // If the element is a column
        if (element.tagName == "COLUMN") {
          // If no wrapper exists, create a new one
          if (!wrapper) {
            wrapper = document.createElement("div");
            wrapper.classList.add("column-wrapper");
            element.parentNode?.insertBefore(wrapper, element); // Insert wrapper before the first column
          }
          // Append the current column to the wrapper
          wrapper.appendChild(element);

          // Change it to a div
          replaceColumnElement(element);
        } else {
          // If a non-column element is encountered, reset the wrapper
          wrapper = null;
        }
      });
    });
  },
});
