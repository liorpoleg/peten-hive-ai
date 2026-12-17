import DownloadIcon from "@mui/icons-material/Download";
import ZoomInIcon from "@mui/icons-material/ZoomIn";
import ZoomOutIcon from "@mui/icons-material/ZoomOut";
import BaseIconButton from "@mui/material/IconButton";
import { useNavigate, useRouterState } from "@tanstack/react-router";
import { ReactNode, useState } from "react";

import { useCourseExercisesRetrieveSuspense } from "src/backend/api/core";
import { ExercisePreviewTypes } from "src/backend/api/core.schemas";
import { ClosableDialog } from "src/components/ClosableDialog";
import { DownloadButton } from "src/components/DownloadButton";

import { useExerciseCss } from "./ExerciseCSS";

export const PreviewDialog = ({
  title,
  previewType,
  downloadCallback,
  exerciseId,
  extraButtons,
  includeHash = true,
  children,
}: {
  title: string;
  previewType: ExercisePreviewTypes;
  downloadCallback: (id: number) => Promise<Blob>;
  exerciseId: number;
  extraButtons?: ReactNode;
  includeHash?: boolean;
  children: (previewWidth: number) => ReactNode;
}) => {
  const { data: exercise } = useCourseExercisesRetrieveSuspense(exerciseId);
  const [previewWidth, setPreviewWidth] = useState(65);
  const previousHash = useRouterState({ select: (state) => state.location.hash });
  const navigate = useNavigate();
  useExerciseCss(exercise);

  return (
    <ClosableDialog
      minWidth={95}
      minHeight={95}
      name={`${exercise.name} ${title}`}
      onClose={() =>
        navigate({
          to: "/course/$subject/$module/$exercise",
          params: {
            subject: exercise.parent_subject,
            module: exercise.parent_module,
            exercise: exercise.id,
          },
          hash: includeHash ? previousHash : undefined,
        })
      }
      titleDirection="ltr"
      extraButtons={
        <>
          {previewType == ExercisePreviewTypes.PDF && (
            <>
              <DownloadButton
                callback={() => downloadCallback(exercise.id)}
                filename={`${exercise.name} ${title}.pdf`}
                tooltip="Download File"
                forceDownload
                //emulate IconButton style, so that this button looks the same as the ZoomIn, ZoomOut, Close buttons next to it
                variant="text"
                color="inherit"
                sx={{ minWidth: 0, padding: "8px", borderRadius: "50%" }}
              >
                <DownloadIcon />
              </DownloadButton>
              <BaseIconButton
                onClick={() => {
                  setPreviewWidth(previewWidth < 95 ? previewWidth + 10 : 95);
                }}
              >
                <ZoomInIcon />
              </BaseIconButton>
              <BaseIconButton
                onClick={() => {
                  setPreviewWidth(previewWidth > 25 ? previewWidth - 10 : 25);
                }}
              >
                <ZoomOutIcon />
              </BaseIconButton>
            </>
          )}
          {extraButtons}
        </>
      }
      open
    >
      {children(previewWidth)}
    </ClosableDialog>
  );
};
