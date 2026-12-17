import OpenInFullIcon from "@mui/icons-material/OpenInFull";
import SyncIcon from "@mui/icons-material/Sync";
import MuiIconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import { createLazyFileRoute } from "@tanstack/react-router";

import {
  useCourseExercisesPreviewRetrieveHook,
  useCourseExercisesRetrieveSuspense,
} from "src/backend/api/core";
import { ExercisePreviewTypes } from "src/backend/api/core.schemas";
import { IconButton } from "src/components/Links";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { useExerciseCss } from "./-components/preview/ExerciseCSS";
import {
  MarkdownPreview,
  DialogSlideshowPreview,
  PdfPreview,
} from "./-components/preview/ExercisePreview";
import { PreviewDialog } from "./-components/preview/PreviewDialog";

const ExercisePreview = () => {
  const { exercise: currentExercise } = Route.useParams();

  const { isSegel, teacher } = useImmutableUserData();
  const { data: exercise } = useCourseExercisesRetrieveSuspense(currentExercise);
  const downloadPreview = useCourseExercisesPreviewRetrieveHook();

  useExerciseCss(exercise);

  return (
    <PreviewDialog
      title={exercise.is_lecture ? "Presentation" : "Instructions"}
      previewType={exercise.preview}
      downloadCallback={downloadPreview}
      exerciseId={exercise.id}
      extraButtons={
        (isSegel || teacher) &&
        exercise.is_lecture &&
        exercise.preview == ExercisePreviewTypes.Markdown && (
          <>
            <Tooltip title="Reload From Disk">
              <MuiIconButton id="slide-reload">
                <SyncIcon />
              </MuiIconButton>
            </Tooltip>
            <Tooltip title="Enter Presenter View">
              <IconButton
                to="/course/$subject/$module/$exercise/fullscreen"
                params={{
                  subject: exercise.parent_subject,
                  module: exercise.parent_module,
                  exercise: exercise.id,
                }}
                hash={undefined}
                target="_blank"
              >
                <OpenInFullIcon />
              </IconButton>
            </Tooltip>
          </>
        )
      }
      includeHash={!exercise.is_lecture}
    >
      {(previewWidth) => (
        <>
          {exercise.preview == ExercisePreviewTypes.PDF && (
            <PdfPreview previewWidth={previewWidth} exerciseId={exercise.id} />
          )}
          {!exercise.is_lecture &&
            exercise.preview == ExercisePreviewTypes.Markdown && (
              <MarkdownPreview exercise={exercise} />
            )}

          {exercise.is_lecture &&
            exercise.preview == ExercisePreviewTypes.Markdown && (
              <DialogSlideshowPreview
                isDark={exercise.style?.startsWith("dark") ?? false}
                exerciseId={exercise.id}
              />
            )}
        </>
      )}
    </PreviewDialog>
  );
};

export const Route = createLazyFileRoute(
  "/course/$subject/$module/$exercise/preview",
)({
  component: ExercisePreview,
});
