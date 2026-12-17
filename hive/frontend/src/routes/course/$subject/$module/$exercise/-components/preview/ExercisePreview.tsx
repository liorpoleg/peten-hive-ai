import Box from "@mui/material/Box";
import DialogContent from "@mui/material/DialogContent";
import { ComponentProps, useEffect, useRef, useState } from "react";

import {
  useCourseExercisesPatbasPreviewRetrieveHook,
  useCourseExercisesPreviewRetrieveHook,
} from "src/backend/api/core";
import { Exercise } from "src/backend/api/core.schemas";
import { Markdown } from "src/components/Markdown";
import { ErrorPrompt } from "src/components/MessagePrompt";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { parseErrorMessage } from "src/utils/parseErrorMessage";

import { Slideshow } from "./Slideshow";

const GenericPreview = ({
  exerciseId,
  onSuccess,
  asset,
  patbas = false,
}: {
  exerciseId: number;
  onSuccess: (value: Blob) => void | PromiseLike<void>;
  asset?: string;
  patbas?: boolean;
}) => {
  const { id } = useImmutableUserData();
  const currentUserId = useRef<number>(undefined);
  const currentExerciseId = useRef<number>(exerciseId);
  const currentAsset = useRef<string | undefined>(asset);
  const currentPatbas = useRef<boolean | undefined>(patbas);

  const [errorMessage, setErrorMessage] = useState("");
  const instructionPreview = useCourseExercisesPreviewRetrieveHook();
  const patbasPreview = useCourseExercisesPatbasPreviewRetrieveHook();
  const downloadPreview = patbas ? patbasPreview : instructionPreview;

  useEffect(() => {
    // Only refetch if user ID changed, asset changed, or if exercise ID changed.
    if (
      currentAsset.current == asset &&
      currentExerciseId.current == exerciseId &&
      currentPatbas.current == patbas &&
      currentUserId.current &&
      id == currentUserId.current
    ) {
      return;
    }
    currentAsset.current = asset;
    currentExerciseId.current = exerciseId;
    currentPatbas.current = patbas;
    currentUserId.current = id;
    downloadPreview(exerciseId, asset ? { asset } : {})
      .then((previewBlob) => {
        onSuccess(previewBlob);
      })
      .catch((error: unknown) => {
        setErrorMessage(parseErrorMessage(error));
      });
  }, [asset, downloadPreview, exerciseId, id, onSuccess, patbas]);

  return (
    <ErrorPrompt
      message={errorMessage}
      onClose={() => {
        setErrorMessage("");
      }}
    />
  );
};

const isRelativeUrl = (url?: string) =>
  url && !(url.startsWith("http://") || url.startsWith("https://"));

const ExerciseMdImage = ({
  exerciseId,
  src,
  patbas,
  ...props
}: {
  exerciseId: number;
  patbas?: boolean;
} & ComponentProps<"img">) => {
  const [data, setData] = useState("");

  return (
    <>
      <GenericPreview
        exerciseId={exerciseId}
        onSuccess={(previewBlob) => {
          setData(URL.createObjectURL(previewBlob));
        }}
        asset={src}
        patbas={patbas}
      />
      <img src={data} {...props} />
    </>
  );
};

export const MarkdownPreview = ({
  exercise,
  patbas,
}: {
  exercise: Exercise;
  patbas?: boolean;
}) => {
  const [data, setData] = useState("");

  return (
    <>
      <GenericPreview
        exerciseId={exercise.id}
        onSuccess={async (previewBlob) => {
          setData(await previewBlob.text());
        }}
        patbas={patbas}
      />
      <DialogContent className="hive-markdown" sx={{ position: "relative" }}>
        <span className="md-header" />
        {data && (
          <Markdown
            // eslint-disable-next-line react/no-unstable-nested-components
            CustomImg={({ src, ...props }) =>
              isRelativeUrl(src) ? (
                <ExerciseMdImage
                  exerciseId={exercise.id}
                  src={src}
                  patbas={patbas}
                  {...props}
                />
              ) : (
                <img src={src} {...props} />
              )
            }
          >
            {data}
          </Markdown>
        )}
      </DialogContent>
    </>
  );
};

export const SlideshowPreview = ({
  exerciseId,
  isFullScreen = false,
  isDark = false,
}: {
  exerciseId: number;
  isFullScreen?: boolean;
  isDark?: boolean;
}) => {
  const [data, setData] = useState("");

  return (
    <>
      <GenericPreview
        exerciseId={exerciseId}
        onSuccess={async (previewBlob) => {
          setData(await previewBlob.text());
        }}
      />
      {data && (
        <Slideshow
          isFullScreen={isFullScreen}
          exerciseId={exerciseId}
          isDark={isDark}
        >
          {data}
        </Slideshow>
      )}
    </>
  );
};

export const DialogSlideshowPreview = ({
  exerciseId,
  isDark,
}: {
  exerciseId: number;
  isDark: boolean;
}) => (
  <Box
    sx={{
      position: "absolute",
      inset: 0,
      display: "flex",
      justifyContent: "center",
      overflow: "hidden",
    }}
  >
    <Box
      sx={{
        height: "100%",
        width: "100%",
      }}
    >
      <SlideshowPreview isDark={isDark} exerciseId={exerciseId} />
    </Box>
  </Box>
);

export const PdfPreview = ({
  exerciseId,
  previewWidth,
  patbas,
}: {
  exerciseId: number;
  previewWidth: number;
  patbas?: boolean;
}) => {
  const [data, setData] = useState("");

  return (
    <>
      <GenericPreview
        exerciseId={exerciseId}
        onSuccess={(previewBlob) => {
          const obj = URL.createObjectURL(previewBlob);
          setData(obj);
        }}
        patbas={patbas}
      />
      <Box
        sx={{
          position: "absolute",
          inset: 0,
          display: "flex",
          justifyContent: "center",
          overflow: "hidden",
        }}
      >
        <Box
          sx={{
            height: "100%",
            minWidth: `${previewWidth}vw`,
          }}
        >
          {data && (
            <object
              type="application/pdf"
              data={`${data}#toolbar=0&view=FitH`}
              style={{ width: "100%", height: "100%" }}
            />
          )}
        </Box>
      </Box>
    </>
  );
};
