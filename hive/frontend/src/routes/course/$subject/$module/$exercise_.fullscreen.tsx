import Box from "@mui/material/Box";
import { createFileRoute } from "@tanstack/react-router";
import { z } from "zod";

import { useCourseExercisesRetrieveSuspense } from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { ExercisePreviewTypes } from "src/backend/api/core.schemas";
import { Protector } from "src/routes/login/-components/Protector";

import { useExerciseCss } from "./$exercise/-components/preview/ExerciseCSS";
import { SlideshowPreview } from "./$exercise/-components/preview/ExercisePreview";

const ExercisePreview = () => {
  const { exercise: currentExercise } = Route.useParams();

  const { data: exercise } = useCourseExercisesRetrieveSuspense(currentExercise);
  useExerciseCss(exercise);

  return (
    <Protector requiredClearance={Clearance.Segel} allowTeacher>
      <Box
        sx={{
          position: "absolute",
          top: 0,
          right: 0,
          width: "100vw",
          height: "100vh",
          zIndex: 10000,
          background: "black",
        }}
      >
        {exercise.is_lecture &&
          exercise.preview == ExercisePreviewTypes.Markdown && (
            <SlideshowPreview
              isDark={exercise.style?.startsWith("dark")}
              isFullScreen
              exerciseId={exercise.id}
            />
          )}
      </Box>
    </Protector>
  );
};

const exerciseSchema = z.object({
  subject: z.coerce.number(),
  module: z.coerce.number(),
  exercise: z.coerce.number(),
});

export const Route = createFileRoute(
  "/course/$subject/$module/$exercise_/fullscreen",
)({
  parseParams: (data) => exerciseSchema.parse(data),
  component: ExercisePreview,
});
