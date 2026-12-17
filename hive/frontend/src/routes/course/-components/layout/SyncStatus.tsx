import Box from "@mui/material/Box";
import CircularProgress from "@mui/material/CircularProgress";
import Link from "@mui/material/Link";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";
import { useQueryClient } from "@tanstack/react-query";
import { ReactNode, useEffect } from "react";

import { SyncStatusEnum } from "src/backend/api/core.schemas";

export const SyncStatus = ({
  courseObject,
  children,
  hideError = false,
}: {
  courseObject: { sync_status?: SyncStatusEnum; sync_message?: string | null };
  children?: ReactNode;
  hideError?: boolean;
}) => {
  const queryClient = useQueryClient();

  useEffect(() => {
    if (
      "sync_status" in courseObject &&
      courseObject.sync_status == SyncStatusEnum.Creating
    ) {
      setTimeout(() => {
        queryClient.invalidateQueries({ queryKey: ["api", "core", "course"] });
      }, 1000);
    }
  }, [courseObject, queryClient]);

  if (!("sync_status" in courseObject)) return children;

  return courseObject.sync_status == SyncStatusEnum.Normal ? (
    children
  ) : courseObject.sync_status == SyncStatusEnum.Creating ? (
    <Stack
      direction="row"
      spacing={2}
      sx={{
        justifyContent: "center",
        alignItems: "center",
        width: "100%",
        p: 2,
      }}
    >
      <CircularProgress color="primary" />
      {!hideError && (
        <Typography sx={{ display: "block" }}>
          Loading from disk... Please wait a bit and{" "}
          <Link
            href="#"
            onClick={(e) => {
              e.preventDefault();
              window.location.reload();
            }}
          >
            refresh the page!
          </Link>
        </Typography>
      )}
    </Stack>
  ) : (
    !hideError && (
      <Box sx={{ p: 2 }}>
        <Typography variant="h4">Failed To Load From Disk!</Typography>
        <Typography>
          This means that there was an invalid file on the filesystem. Please delete
          this from hive (make sure to copy the folder first!), fix or delete the
          problematic file, and re-create this.
        </Typography>
        <Typography variant="h4">Error Details</Typography>
        <Typography>{courseObject.sync_message}</Typography>
      </Box>
    )
  );
};
