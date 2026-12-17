import AppsIcon from "@mui/icons-material/Apps";
import ContentCopyIcon from "@mui/icons-material/ContentCopy";
import UndoIcon from "@mui/icons-material/Undo";
import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useQueryClient } from "@tanstack/react-query";
import { useState } from "react";

import {
  useQueuesDeleteNewCreate,
  useQueuesRetrieveSuspense,
} from "src/backend/api/core";
import { CourseUser } from "src/backend/api/core.schemas";
import { DestroyDialog } from "src/backend/components/DestroyDialog";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { DuplicateQueueCreate } from "src/backend/forms/DuplicateQueue";
import { QueueEdit } from "src/backend/forms/Queue";
import { Boundary } from "src/components/Boundary";
import { TitleStack } from "src/components/TitleStack";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { Item } from "./Item";
import { QueueItems } from "./QueueItems";
import { FilterableQueueMatrix, QueueMatrix } from "./QueueMatrix";

export const Queue = ({
  id,
  user = undefined,
}: {
  id: number;
  user?: CourseUser;
}) => {
  const [showMatrix, setShowMatrix] = useState(false);
  const [deleteDialog, setDeleteDialog] = useState(false);

  const { data: queue } = useQueuesRetrieveSuspense(id);
  const queryClient = useQueryClient();

  const mutation = useQueuesDeleteNewCreate();
  const { isSegel } = useImmutableUserData();
  return (
    <>
      <Box sx={{ width: "100%", overflowX: "hidden", mb: 2 }}>
        <TitleStack>
          <Typography variant="h5">{queue.name}</Typography>
          <Tooltip title="Queue Matrix">
            <IconButton
              onClick={() => {
                setShowMatrix(!showMatrix);
              }}
              color="primary"
            >
              <AppsIcon />
            </IconButton>
          </Tooltip>
          {isSegel && (
            <>
              <ObjectButton edit icon name="Queue">
                {(closeCallback) => (
                  <QueueEdit
                    id={queue.id}
                    onCancel={closeCallback}
                    onDestroy={closeCallback}
                    onUpdate={closeCallback}
                  />
                )}
              </ObjectButton>
              <ObjectButton
                edit={false}
                icon
                name="Duplicate Queue"
                customIcon={<ContentCopyIcon />}
                customTitle="Duplicate Queue"
              >
                {(closeCallback) => (
                  <DuplicateQueueCreate
                    id={queue.id}
                    onCancel={closeCallback}
                    onUpdate={closeCallback}
                  />
                )}
              </ObjectButton>
              <Tooltip title="Delete All New Assignments">
                <IconButton
                  color="error"
                  onClick={() => {
                    setDeleteDialog(true);
                  }}
                >
                  <UndoIcon />
                </IconButton>
              </Tooltip>
              <DestroyDialog
                open={deleteDialog}
                onClose={() => {
                  setDeleteDialog(false);
                }}
                onDestroy={() => {
                  mutation.mutate(
                    { id },
                    {
                      onSuccess: () => {
                        queryClient.invalidateQueries({
                          queryKey: ["api", "core", "assignments"],
                        });
                      },
                    },
                  );

                  setDeleteDialog(false);
                }}
                name="all new assignments for this queue"
              />
            </>
          )}
        </TitleStack>
        <Box sx={{ maxWidth: "50%", marginBottom: "0.3rem" }}>
          <Typography variant="body1" sx={{ textAlign: "left" }}>
            {queue.description}
          </Typography>
        </Box>
        {isSegel && (
          <Box sx={{ overflowX: "auto" }}>
            <Item
              nested={0}
              color={queue.subject_color}
              defaultColor="primary"
              sx={{ flexDirection: "row" }}
              top
            >
              <QueueItems
                id={id}
                nested={0}
                color={queue.subject_color ?? undefined}
              />
            </Item>
          </Box>
        )}
      </Box>
      <Boundary ui>
        {showMatrix && (
          <Box sx={{ my: 2 }}>
            {user ? (
              <QueueMatrix
                queue={queue}
                users={[user]}
                hideUser
                expandedByDefault
                notExpandable
                notOrientable
                noTitle
              />
            ) : (
              <FilterableQueueMatrix
                queue={queue}
                alwaysExpanded
                title={undefined}
              />
            )}
          </Box>
        )}
      </Boundary>
    </>
  );
};
