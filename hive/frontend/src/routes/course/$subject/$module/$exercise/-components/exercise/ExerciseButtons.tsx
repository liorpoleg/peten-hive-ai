import FolderIcon from "@mui/icons-material/Folder";
import FolderSpecialIcon from "@mui/icons-material/FolderSpecial";
import SlideshowIcon from "@mui/icons-material/Slideshow";
import TipsAndUpdatesIcon from "@mui/icons-material/TipsAndUpdates";
import VisibilityIcon from "@mui/icons-material/Visibility";
import Tooltip from "@mui/material/Tooltip";
import { useRouterState } from "@tanstack/react-router";

import {
  useCourseExercisesPatbasFilesRetrieveHook,
  useCourseExercisesStudentFilesRetrieveHook,
} from "src/backend/api/core";
import {
  Assignment,
  Exercise,
  ExercisePreviewTypes,
  PatbasEnum,
} from "src/backend/api/core.schemas";
import { DownloadButton } from "src/components/DownloadButton";
import { Button } from "src/components/Links";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
export const ExerciseButtons = ({
  exercise,
  assignment,
}: {
  exercise: Exercise;
  assignment?: Assignment;
}) => {
  const patbasFilesDownloader = useCourseExercisesPatbasFilesRetrieveHook();
  const studentFilesDownloader = useCourseExercisesStudentFilesRetrieveHook();
  const userId = useRouterState({ select: (state) => state.location.hash });

  const { isChecker } = useImmutableUserData();

  const shouldShowPatbas =
    !exercise.is_lecture &&
    ((isChecker && exercise.patbas != PatbasEnum.Never) || assignment?.patbas);

  const patbasSx =
    exercise.patbas === PatbasEnum.Always
      ? { bgcolor: "#d32f2f", "&:hover": { bgcolor: "#b71c1c" } }
      : exercise.patbas === PatbasEnum.On_Done
        ? { bgcolor: "#ed6c02", "&:hover": { bgcolor: "#c75100" } }
        : { bgcolor: "#757575", "&:hover": { bgcolor: "#616161" } };

  return (
    <>
      {exercise.preview != ExercisePreviewTypes.Disabled && (
        <Tooltip
          title={exercise.is_lecture ? "View Presentation" : "View Instructions"}
        >
          <Button
            sx={{ ml: 2 }}
            variant="contained"
            to="/course/$subject/$module/$exercise/preview"
            params={{
              subject: exercise.parent_subject,
              module: exercise.parent_module,
              exercise: exercise.id,
            }}
            hash={exercise.is_lecture ? undefined : userId}
          >
            {exercise.is_lecture ? <SlideshowIcon /> : <VisibilityIcon />}
          </Button>
        </Tooltip>
      )}

      {exercise.download && (
        <DownloadButton
          callback={() => studentFilesDownloader(exercise.id)}
          filename={`${exercise.name}.zip`}
          tooltip="Download Instruction Files"
          variant="contained"
          sx={{ ml: 2 }}
        >
          <FolderIcon />
        </DownloadButton>
      )}

      {shouldShowPatbas && (
        <>
          {exercise.patbas_preview != ExercisePreviewTypes.Disabled && (
            <Tooltip title="View School Solution">
              <Button
                sx={{ ml: 2, ...patbasSx }}
                variant="contained"
                to="/course/$subject/$module/$exercise/patbas"
                params={{
                  subject: exercise.parent_subject,
                  module: exercise.parent_module,
                  exercise: exercise.id,
                }}
                hash={userId}
              >
                <TipsAndUpdatesIcon />
              </Button>
            </Tooltip>
          )}
          {exercise.patbas_download && (
            <DownloadButton
              callback={() => patbasFilesDownloader(exercise.id)}
              filename={`${exercise.name} Patbas.zip`}
              tooltip="Download School Solution Files"
              color="secondary"
              variant="contained"
              sx={{ ml: 2, ...patbasSx }}
            >
              <FolderSpecialIcon />
            </DownloadButton>
          )}
        </>
      )}
    </>
  );
};
