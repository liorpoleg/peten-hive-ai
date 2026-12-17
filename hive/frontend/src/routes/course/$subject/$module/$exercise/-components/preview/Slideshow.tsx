import "reveal.js/dist/reveal.css";
import "reveal.js/plugin/highlight/monokai.css";
import "@fortawesome/fontawesome-free/css/fontawesome.min.css";
import "@fortawesome/fontawesome-free/css/all.min.css";
import Snackbar from "@mui/material/Snackbar";
import { useRouterState } from "@tanstack/react-router";
import { ReactNode, useEffect, useRef, useState } from "react";
import Reveal from "reveal.js";
import Highlight from "reveal.js/plugin/highlight/highlight.esm";
import Markdown from "reveal.js/plugin/markdown/markdown.esm";
import Notes from "reveal.js/plugin/notes/notes.esm";

import { useCourseExercisesPreviewRetrieveHook } from "src/backend/api/core";
import { Loader } from "src/components/Loading";
import { ErrorPrompt } from "src/components/MessagePrompt";

import { BidiPlugin } from "./plugins/bidiPlugin";
import { Chalkboard } from "./plugins/chalkboard";
import { ChartPlugin } from "./plugins/chartPlugin";
import { ColumnPlugin } from "./plugins/columnPlugin";
import { FlexPlugin } from "./plugins/flexPlugin";
import { Images } from "./plugins/images";
import { incrementalPlugin } from "./plugins/incrementalPlugin";
import { MathPlugin } from "./plugins/mathPlugin";
import { Mermaid } from "./plugins/mermaidPlugin";
import { StepsPlugin } from "./plugins/stepsPlugin";
import { UpdatePlugin } from "./plugins/updatePlugin";
import { SlideshowControlButtons } from "./SlideshowControlButtons";
import { useCssImport } from "./useCSSImport";
export const Slideshow = ({
  children,
  exerciseId,
  isFullScreen,
  isDark,
}: {
  children: ReactNode;
  exerciseId: number;
  isFullScreen: boolean;
  isDark: boolean;
}) => {
  const deckDivRef = useRef<HTMLDivElement>(null);
  const deckRef = useRef<Reveal.Api>(null);
  const statusRef = useRef<boolean>(false);
  const initializedRef = useRef<boolean>(false);
  const [errorMessage, setErrorMessage] = useState("");
  const downloadPreview = useCourseExercisesPreviewRetrieveHook();
  const [fullscreenMessage, setFullscreenMessage] = useState(false);
  const { isLoading, location } = useRouterState({
    select: (state) => ({ isLoading: state.isLoading, location: state.location }),
  });
  const [isReady, setIsReady] = useState(false);
  const isControlScreen =
    isFullScreen &&
    "receiver" in location.search &&
    (!("controls" in location.search) ||
      !!(location.search as { controls: string }).controls);

  useEffect(() => {
    if (isLoading) {
      if (initializedRef.current && deckRef.current) {
        deckRef.current.destroy();
      }
    }
  }, [isLoading]);

  // Notice that all reveal css is loaded dynamically to preserve priority
  // and make sure it is loaded in the correct order.
  useCssImport(async () =>
    isDark
      ? await import("reveal.js/dist/theme/black.css?raw")
      : await import("reveal.js/dist/theme/white.css?raw"),
  );

  useCssImport(async () => await import("./default.css?raw"));

  useCssImport(async () => (isDark ? await import("./dark.css?raw") : null));

  useEffect(() => {
    if (statusRef.current) return;
    statusRef.current = true;

    const ImagesPlugin = () =>
      Images(
        (src: string) => downloadPreview(exerciseId, { asset: src }),
        setErrorMessage,
      );

    const ChalkboardPlugin = () => Chalkboard(exerciseId, isDark);
    const MermaidPlugin = () => Mermaid(isDark);

    // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
    deckRef.current = new Reveal(deckDivRef.current!, {
      transition: "none",
      embedded: true,
      center: false,
      plugins: [
        Markdown,
        UpdatePlugin,
        StepsPlugin,
        ColumnPlugin,
        ImagesPlugin,
        FlexPlugin,
        MathPlugin,
        ChartPlugin,
        MermaidPlugin,
        Highlight,
        incrementalPlugin,
        BidiPlugin, // Make sure BiDi is last so everything is rtl or ltr correctly
        ...(isFullScreen ? [Notes, ChalkboardPlugin] : []),
      ],
      markdown: {
        gfm: true,
      },
      hash: false,
      respondToHashChanges: false,
      history: false,
      controls: false,
      width: 1440,
      height: 810,
      margin: 0.1,
      rtl: true,
      navigationMode: "linear",
      disableLayout: true,
    });
    // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
    deckDivRef.current!.style.opacity = "0";
    deckRef.current.initialize().then(() => {
      setTimeout(() => {
        // eslint-disable-next-line @typescript-eslint/no-non-null-assertion
        deckDivRef.current!.style.opacity = "1";
        setIsReady(true);
      }, 1100);
      if (deckRef.current) {
        deckRef.current.layout();
        if (isFullScreen && !location.searchStr) {
          (
            deckRef.current.getPlugin("notes") as unknown as { open: () => void }
          ).open();
          setFullscreenMessage(true);
        }
      }
      statusRef.current = true;
      initializedRef.current = true;
    });

    return;
  }, [downloadPreview, exerciseId, isDark, isFullScreen, location.searchStr]);

  return (
    <>
      {!isReady && <Loader loading skeleton full />}
      <Snackbar
        open={fullscreenMessage}
        autoHideDuration={2000}
        anchorOrigin={{ vertical: "top", horizontal: "center" }}
        onClose={() => {
          setFullscreenMessage(false);
        }}
        message="Press »F« on your keyboard to view in fullscreen mode"
        transitionDuration={500}
      />
      <ErrorPrompt
        message={errorMessage}
        onClose={() => {
          setErrorMessage("");
        }}
      />
      <div
        className="reveal hive"
        ref={deckDivRef}
        style={{ transition: "all ease-in-out 1s" }}
      >
        <div className="slides">
          <span className="md-header" />
          <section data-markdown="">
            <script type="text/template">{children}</script>
          </section>
        </div>
        {isControlScreen && <SlideshowControlButtons isDark={isDark} />}
      </div>
    </>
  );
};
