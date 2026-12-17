import Chart, { ChartComponentLike, ChartConfiguration } from "chart.js/auto";
import ChartDataLabels from "chartjs-plugin-datalabels";
import Reveal from "reveal.js";

type DefaultSettings = Record<string, any>;

const applyDefaults = (obj: any, defs: DefaultSettings): any => {
  for (const key in defs) {
    // eslint-disable-next-line @typescript-eslint/no-unsafe-member-access
    if (obj[key] === undefined) {
      // eslint-disable-next-line @typescript-eslint/no-unsafe-assignment, @typescript-eslint/no-unsafe-member-access
      obj[key] = defs[key];
    } else if (
      typeof defs[key] === "object" &&
      defs[key] !== null &&
      !Array.isArray(defs[key])
    ) {
      // eslint-disable-next-line @typescript-eslint/no-unsafe-assignment, @typescript-eslint/no-unsafe-member-access, @typescript-eslint/no-unsafe-argument
      obj[key] = applyDefaults(obj[key] ?? {}, defs[key]);
    }
  }
  return obj;
};

export const ChartPlugin = () => ({
  id: "chart",
  init: (deck: Reveal.Api) => {
    const element = deck.getRevealElement();
    if (!element) return;
    const canvasElements = element.querySelectorAll("pre code.chart");

    Array.from(canvasElements).map((el) => {
      const d = document.createElement("div");
      d.className = "canvas_element";
      d.innerHTML = el.innerHTML;
      el.parentElement?.replaceChild(d, el);
    });

    deck.on("ready", () => {
      setTimeout(() => {
        const canvasElements = element.querySelectorAll("pre div.canvas_element");
        Array.from(canvasElements).map((el) => {
          try {
            // eslint-disable-next-line @typescript-eslint/no-unsafe-assignment
            const config = applyDefaults(JSON.parse(el.innerHTML), {
              type: "line",
              options: { responsive: true, maintainAspectRatio: false },
              data: { labels: null, datasets: [] },
            });

            const div = document.createElement("div");
            div.style.position = "relative";
            div.style.flexShrink = "2";
            div.style.height = "100%";
            const canvas = document.createElement("canvas");
            div.appendChild(canvas);
            Chart.register(ChartDataLabels as ChartComponentLike);
            Chart.defaults.font.size = 30;
            new Chart(canvas, {
              ...(config as ChartConfiguration),
              plugins: [
                {
                  id: "reveal_layout",
                  afterLayout: () => {
                    deck.layout();
                  },
                },
              ],
            });
            el.parentElement?.replaceWith(div);
          } catch (e) {
            el.innerHTML = e as string;
          }
        });
      }, 1000);
    });
  },
});
