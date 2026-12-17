import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Dialog from "@mui/material/Dialog";
import Stack from "@mui/material/Stack";
import { useTheme } from "@mui/material/styles";
import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import { useManagementUsersMePartialUpdate } from "src/backend/api/core";
import { StatusEnum } from "src/backend/api/core.schemas";
import { FramerFade } from "src/components/ClosableDialog";
import { useAllUserData } from "src/routes/login/-components/hooks";

import { messageWorker } from "./notifications/messageWorker";
import { ToiletAsciiArt } from "./toiletAsciiArt";

export const ToiletDialog = () => {
  const { status } = useAllUserData("status");
  const isInToilet = status == StatusEnum.Toilet;
  const mutation = useManagementUsersMePartialUpdate();

  const [artIndex, setArtIndex] = useState(0);
  const theme = useTheme();
  const queryClient = useQueryClient();
  const update = () => {
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "management", "users", "me"],
    });
  };

  const closeToilet = () => {
    mutation.mutate({ data: { status: StatusEnum.Present } }, { onSuccess: update });
  };

  useEffect(() => {
    if (isInToilet) {
      setArtIndex(Math.floor(Math.random() * ToiletAsciiArt.length));
    }
    messageWorker({ type: "student/toilet", isInToilet });
  }, [isInToilet]);

  return (
    <Dialog
      fullScreen
      open={isInToilet}
      sx={{ maxHeight: "100vh", cursor: "url(/cursor.svg) 2 2, auto" }}
      onClick={closeToilet}
      slots={{
        transition: FramerFade,
      }}
    >
      <Stack
        justifyContent="center"
        alignItems="center"
        spacing={2}
        sx={{
          backgroundColor: "#000000",
          color: theme.palette.primary.main,
          maxHeight: "100vh",
          minHeight: "100vh",
          fontSize: "0.7vw",
        }}
      >
        <Box>
          <pre>{ToiletAsciiArt[artIndex]}</pre>
          <Button onClick={closeToilet}>Return</Button>
        </Box>
      </Stack>
    </Dialog>
  );
};
