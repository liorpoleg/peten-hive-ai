import { useEffect, useState } from "react";

const useImport = (
  importer: () => Promise<typeof import("*?raw") | null>,
  setOutput: (output: string) => void,
) => {
  useEffect(() => {
    const callback = async () => {
      const sheet = await importer();
      if (sheet) {
        setOutput(sheet.default);
      }
    };

    callback();
  }, [importer, setOutput]);
};

export const useCssImport = (
  importer: () => Promise<typeof import("*?raw") | null>,
) => {
  const [sheet, setSheet] = useState<string | null>(null);

  useImport(importer, setSheet);

  useEffect(() => {
    const style = document.createElement("style");
    const head = document.head;
    const exerciseCSS = document.getElementById("exercise-style");
    if (sheet) {
      style.innerHTML = sheet;
      head.insertBefore(style, exerciseCSS);
    }

    return () => {
      style.remove();
    };
  }, [sheet]);
};
