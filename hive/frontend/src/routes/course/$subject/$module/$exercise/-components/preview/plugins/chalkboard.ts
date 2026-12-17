/**
 * Chalkboard Plugin for Reveal.js Presentations
 *
 * This plugin adds an interactive chalkboard feature to Reveal.js presentations,
 * allowing users to draw and erase paths on a canvas overlay for each slide. The
 * drawings are stored in local storage to provide persistence across sessions and
 * synchronization across multiple tabs, making it ideal for presenter mode with
 * presenter notes.
 *
 * Note that buttons are not added by this plugin, to allow them to be React Components.
 * They are event-listened on from the plugin based on their IDs.
 */

import Reveal from "reveal.js";

/**
 * Type Definitions
 */
interface Point {
  x: number;
  y: number;
}

enum PathType {
  draw = "draw",
  erase = "erase",
}

interface Path {
  points: Point[];
  color: string;
}

type ChalkboardData = Record<string, Path[] | undefined>;

/**
 * Constants
 */
const LOCAL_STORAGE_KEY = "presentation-chalkboard";
const CHALKBOARD_CLASS = "reveal-chalkboard";

// These are MUI icons manually converted here to cursers.
const svgToMouse = (svg: string) =>
  `url(data:image/svg+xml;base64,${btoa(svg)}) 3 0, auto`;

const ERASE_MOUSE = (isDark: boolean) =>
  svgToMouse(
    `<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewport="0 0 32 32">
    <path fill="${isDark ? "white" : "black"}" d="m 13.269261,21.477853 0.791892,-0.610661 4.885287,6.335138 c 0.671727,0.871082 1.934025,1.03419 2.805106,0.362463 l 1.583784,-1.221322 c 0.871082,-0.671727 1.03419,-1.934025 0.362463,-2.805105 l -4.885286,-6.335138 0.791892,-0.610662 c 2.185623,-1.685423 2.591581,-4.827142 0.906157,-7.0127654 L 16.235931,4.0365547 1.9818697,15.02845 6.2564954,20.571696 c 1.6854239,2.185623 4.8271426,2.591581 7.0127656,0.906157 m -8.4822852,-6.08694 1.5837845,-1.221322 1.8319826,2.375677 c 0.3358634,0.43554 0.9670123,0.517095 1.4025528,0.181231 0.4355413,-0.335863 0.5170953,-0.967011 0.181231,-1.402552 l -1.8319818,-2.375678 1.5837848,-1.221321 1.8319823,2.375677 c 0.335864,0.435541 0.967013,0.517095 1.402553,0.181232 0.435541,-0.335864 0.517095,-0.967013 0.181232,-1.402554 l -1.831982,-2.375677 1.583783,-1.2213218 1.831983,2.3756778 c 0.335863,0.43554 0.967012,0.517094 1.402553,0.181231 0.43554,-0.335863 0.517095,-0.967012 0.181231,-1.402554 l -1.831982,-2.3756765 1.583785,-1.2213217 3.053304,3.9594622 c 1.00759,1.306622 0.762928,3.200069 -0.543695,4.207659 l -6.335138,4.885287 c -1.306622,1.00759 -3.2000686,0.762928 -4.207659,-0.543695 z"/>
  </svg>`,
  );

const DRAW_MOUSE = (fill: string, isDark: boolean) =>
  svgToMouse(
    `<svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewport="0 0 32 32">
      <path d="m 11.846526,8.5051807 c 0,-2.7712416 -2.2370263,-5.0082681 -5.008268,-5.0082681 -2.1869437,0 -3.3388454,-1.9365303 -3.3388454,-3.33884538 C 1.4627169,1.6939361 0.16056721,4.3149297 0.16056721,6.835758 c 0,3.689425 2.98826659,6.677691 6.67769079,6.677691 2.7712417,0 5.008268,-2.237027 5.008268,-5.0082683 M 27.489017,31.392966 29.726043,29.15594 a 1.662578,1.662578 0 0 0 0,-2.353887 L 14.768016,11.844026 10.177103,16.434939 25.135131,31.392966 c 0.651075,0.651075 1.702811,0.651075 2.353886,0"
        fill="${fill}" style="stroke-width:1; stroke:${isDark ? "white" : "black"}"/>
    </svg>`,
  );

export const Chalkboard = (exerciseId: number, isDark: boolean) => {
  let currentSlideNumber = "0.0";
  let action = PathType.draw;
  let currentColor = isDark ? "#ffffff" : "#000000";

  let canvas: HTMLCanvasElement | null = null;
  let context: CanvasRenderingContext2D | null = null;

  let paths: Path[] = [];
  let currentPath: Path | undefined = undefined;

  /**
   * Drawing
   */
  // Every time something changes (user drew or localstorage changed)
  // We clear the canvas and re-draw every path.
  const redrawPaths = () => {
    if (!canvas || !context) return;
    const _context = context;
    _context.clearRect(0, 0, canvas.width, canvas.height);
    paths.forEach((path: Path) => {
      _context.strokeStyle = path.color;
      _context.beginPath();
      path.points.forEach((point, index) => {
        if (index === 0) {
          _context.moveTo(point.x, point.y);
        } else {
          _context.lineTo(point.x, point.y);
        }
      });
      _context.stroke();
    });
  };

  /**
   * LocalStorage - we save data to local storage to sync between tabs in presenter view
   */
  const getData = () => {
    const data = localStorage.getItem(`${LOCAL_STORAGE_KEY}_${exerciseId}`);
    if (data) {
      return JSON.parse(data) as ChalkboardData;
    }
    return {} as ChalkboardData;
  };

  const savePaths = () => {
    const data = getData();
    data[currentSlideNumber] = paths;
    localStorage.setItem(`${LOCAL_STORAGE_KEY}_${exerciseId}`, JSON.stringify(data));
  };

  const updatePaths = () => {
    const data = getData();
    paths = data[currentSlideNumber] ?? [];
    redrawPaths();
  };

  /**
   * Actions
   */
  // Erase Path
  const erasePath = (event: MouseEvent) => {
    event.preventDefault();
    const eraseRadius = 15; // Remove all paths in this radius from cursor
    paths = paths.filter(
      (path) =>
        !path.points.some(
          (point) =>
            Math.abs(point.x - event.offsetX) < eraseRadius &&
            Math.abs(point.y - event.offsetY) < eraseRadius,
        ),
    );
    redrawPaths();
    savePaths();
  };

  // When starting to draw, add a new path entry
  const startPath = (event: MouseEvent) => {
    event.preventDefault();
    currentPath = {
      points: [{ x: event.offsetX, y: event.offsetY }],
      color: currentColor,
    };
    paths.push(currentPath);
    savePaths();
  };

  // Add a point to the current path
  const drawPath = (event: MouseEvent) => {
    event.preventDefault();
    if (!currentPath) return;
    currentPath.points.push({ x: event.offsetX, y: event.offsetY });
    redrawPaths();
    savePaths();
  };

  // Cursor pressed event handler
  const draw = (event: MouseEvent) => {
    if (!canvas) return;
    const _canvas = canvas;

    event.preventDefault();

    const [startCallback, continueCallback] =
      action == PathType.erase ? [erasePath, erasePath] : [startPath, drawPath];

    startCallback(event);

    const stop = () => {
      _canvas.removeEventListener("mousemove", continueCallback);
      _canvas.removeEventListener("mouseup", stop);
      _canvas.removeEventListener("mouseout", stop);
    };

    _canvas.addEventListener("mousemove", continueCallback);
    _canvas.addEventListener("mouseup", stop);
    _canvas.addEventListener("mouseout", stop);
  };

  /**
   * Helper Functions
   */

  // Set the cursor icon
  const setCursor = () => {
    if (!canvas) return;

    canvas.style.cursor =
      action == PathType.erase
        ? ERASE_MOUSE(isDark)
        : DRAW_MOUSE(currentColor, isDark);
  };

  // Canvases are special elements in that css width:100% is not enough, and their width must be manually specified.
  const resizeCanvas = () => {
    if (!canvas) return;
    if (!canvas.parentElement) return;
    canvas.width = canvas.parentElement.clientWidth;
    canvas.height = canvas.parentElement.clientHeight;
  };

  const clearCanvas = () => {
    paths = [];
    redrawPaths();
    savePaths();
  };

  const toggleEditing = (editing?: boolean) => {
    if (!canvas) return;

    if (editing) {
      canvas.style.pointerEvents = "all";
    } else {
      canvas.style.pointerEvents =
        canvas.style.pointerEvents == "none" || action != PathType.draw
          ? "all"
          : "none";
    }
    action = PathType.draw;
    setCursor();
  };

  const toggleErasing = () => {
    if (!canvas) return;

    canvas.style.pointerEvents =
      canvas.style.pointerEvents == "none" || action != PathType.erase
        ? "all"
        : "none";
    action = PathType.erase;
    setCursor();
  };

  /**
   * Reveal Plugin API
   */
  return {
    id: "chalkboard",
    init: (deck: Reveal.Api) => {
      const slides = deck.getSlides();
      const revealElement = deck.getRevealElement();

      // Callback to set the current slide, getting the correct canvas and context
      const setSlide = () => {
        const indices = deck.getIndices();
        currentSlideNumber = `${indices.h}.${indices.v}`;

        if (canvas) {
          canvas.removeEventListener("mousedown", draw);
        }

        const slide = deck.getCurrentSlide();

        canvas = slide.querySelector<HTMLCanvasElement>(
          `canvas.${CHALKBOARD_CLASS}`,
        );
        if (!canvas) return;

        context = canvas.getContext("2d", { willReadFrequently: true });
        if (!context) return;

        context.lineCap = "round";
        context.lineWidth = 2;
        canvas.style.pointerEvents = "none";

        resizeCanvas();
        setCursor();
        updatePaths();

        canvas.addEventListener("mousedown", draw);
      };

      // Create the canvases!
      Array.from(slides).map((slide) => {
        const canvas = document.createElement("canvas");
        canvas.className = CHALKBOARD_CLASS;
        canvas.style.position = "absolute";
        canvas.style.width = "100%";
        canvas.style.top = "0";
        canvas.style.left = "0";
        canvas.style.right = "0";
        canvas.style.bottom = "0";
        canvas.style.pointerEvents = "none";
        canvas.style.height = "100%";
        canvas.style.zIndex = "1000";
        slide.insertBefore(canvas, slide.firstChild);
      });

      /**
       * Event Listeners
       */

      deck.on("slidechanged", setSlide);
      deck.on("ready", setSlide);

      window.addEventListener("storage", updatePaths);

      deck.addKeyBinding(
        { keyCode: 67, key: "C", description: "Toggle chalkboard" },
        () => {
          toggleEditing();
        },
      );

      deck.addKeyBinding(
        { keyCode: 8, key: "BACKSPACE", description: "Clear chalkboard" },
        clearCanvas,
      );

      // Assume buttons are added in react.

      revealElement
        ?.querySelector<HTMLInputElement>("#chalkboard-color input")
        ?.addEventListener("change", (event) => {
          toggleEditing(true);
          currentColor = (event.target as HTMLInputElement).value;
          setCursor();
        });

      revealElement
        ?.querySelector<HTMLInputElement>("#chalkboard-draw")
        ?.addEventListener("click", () => {
          toggleEditing();
        });

      revealElement
        ?.querySelector<HTMLInputElement>("#chalkboard-erase")
        ?.addEventListener("click", toggleErasing);

      revealElement
        ?.querySelector<HTMLInputElement>("#chalkboard-clear")
        ?.addEventListener("click", clearCanvas);
    },

    destroy: () => {
      window.removeEventListener("storage", updatePaths);
    },
  };
};
