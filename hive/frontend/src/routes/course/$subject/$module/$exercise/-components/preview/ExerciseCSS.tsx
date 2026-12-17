import { useEffect } from "react";

import { Exercise } from "src/backend/api/core.schemas";

export const useExerciseCss = (exercise: Exercise) => {
  useEffect(() => {
    if (!exercise.style) return;
    const head = document.head;
    const link = document.createElement("link");

    link.type = "text/css";
    link.rel = "stylesheet";
    link.href = `/static/${exercise.style}`;
    link.id = "exercise-style";

    head.appendChild(link);

    return () => {
      head.removeChild(link);
    };
  }, [exercise.style]);
};
