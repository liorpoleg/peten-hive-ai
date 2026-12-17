import { createLazyFileRoute } from "@tanstack/react-router";

import {
  useCourseExercisesPatbasPreviewRetrieveHook,
  useCourseExercisesRetrieveSuspense,
} from "src/backend/api/core";
import { ExercisePreviewTypes } from "src/backend/api/core.schemas";

import { useExerciseCss } from "./-components/preview/ExerciseCSS";
import { MarkdownPreview, PdfPreview } from "./-components/preview/ExercisePreview";
import { PreviewDialog } from "./-components/preview/PreviewDialog";

const ExercisePreview = () => {
  const { exercise: currentExercise } = Route.useParams();

  const { data: exercise } = useCourseExercisesRetrieveSuspense(currentExercise);
  const downloadPreview = useCourseExercisesPatbasPreviewRetrieveHook();

  useExerciseCss(exercise);

  return (
    <PreviewDialog
      title="School Solution"
      previewType={exercise.patbas_preview ?? ExercisePreviewTypes.Disabled}
      downloadCallback={downloadPreview}
      exerciseId={exercise.id}
    >
      {(previewWidth) => (
        <>
          {exercise.patbas_preview == ExercisePreviewTypes.PDF && (
            <PdfPreview
              previewWidth={previewWidth}
              exerciseId={exercise.id}
              patbas
            />
          )}
          {exercise.patbas_preview == ExercisePreviewTypes.Markdown && (
            <MarkdownPreview exercise={exercise} patbas />
          )}
        </>
      )}
    </PreviewDialog>
  );
};

export const Route = createLazyFileRoute(
  "/course/$subject/$module/$exercise/patbas",
)({
  component: ExercisePreview,
});
