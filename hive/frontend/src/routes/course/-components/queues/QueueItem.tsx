import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import KeyboardArrowLeftIcon from "@mui/icons-material/KeyboardArrowLeft";
import ViewColumnIcon from "@mui/icons-material/ViewColumn";
import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import Paper from "@mui/material/Paper";
import { darken, lighten, useTheme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import { useState } from "react";

import { Queue, QueueItem as QueueItemType } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { QueueItemEdit } from "src/backend/forms/QueueItem";
import { Boundary } from "src/components/Boundary";
import { useResettingState } from "src/components/useResettingState";
import { ExerciseTitle } from "src/routes/course/-components/exercises/ExerciseTitle";

import { Arrow } from "./Arrow";
import { Item } from "./Item";
import { QueueItems } from "./QueueItems";
import { QueueTitle } from "./QueueTitles";

interface QueueItemProps {
  active?: boolean;
  overlay?: boolean;
  queueItem: QueueItemType;
  nested: number;
  parentId: number;
  collapsed?: boolean;
  color?: string;
}

const getTitleLength = (queue: Queue | null) => {
  if (!queue) return 0;
  const subject_length =
    queue.subject_name && queue.subject_symbol
      ? queue.subject_name.length + queue.subject_symbol.length + 4
      : 0;
  const module_length =
    queue.module_name && queue.module_order
      ? queue.module_name.length + queue.module_order.length + 4
      : 0;
  const user_length = queue.user_name ? queue.user_name.length + 4 : 0;
  const name_length = queue.name.length;
  return (subject_length + module_length + name_length + user_length) * 8 + 30;
};

const QueueItemContents = ({
  queueItem,
  nested,
  collapsed,
  overlay = false,
  active = false,
}: Omit<QueueItemProps, "parentId" | "itemColor">) => {
  const [expanded, setExpanded] = useResettingState(!collapsed);
  const actuallyExpanded = expanded && !active && !overlay;

  const [open, setOpen] = useState(false);

  const titleLength = getTitleLength(queueItem.nested_queue);
  return (
    <>
      {queueItem.nested_queue && (
        <>
          <Box
            sx={{
              width: "100%",
              textAlign: "left",
              position: "absolute",
              top: 0,
              left: 12,
              zIndex: 1,
            }}
          >
            <QueueTitle
              queue={queueItem.nested_queue}
              disabled={!queueItem.enabled}
            />
          </Box>
          <Item
            nested={nested + 1}
            color={queueItem.nested_queue.subject_color}
            defaultColor="primary"
            sx={{
              flexDirection: "column",
              pt: "2em",
            }}
            overlay={overlay}
          >
            <Box
              sx={{
                display: "flex",
                flexDirection: "row",
                alignItems: "center",
                justifyContent: "space-between",
                minWidth: titleLength,
                minHeight: 60,
              }}
            >
              <Boundary ui spinner>
                {actuallyExpanded && (
                  <QueueItems id={queueItem.nested_queue.id} nested={nested + 1} />
                )}
                <Box sx={{ flexGrow: 1, display: "flex", justifyContent: "center" }}>
                  <Box>
                    <Tooltip
                      title={
                        actuallyExpanded ? "Hide queue items" : "Show queue items"
                      }
                      open={open}
                      onMouseEnter={() => {
                        setOpen(true);
                      }}
                      onMouseLeave={() => {
                        setOpen(false);
                      }}
                    >
                      <IconButton
                        color="inherit"
                        onClick={() => {
                          setExpanded(!actuallyExpanded);
                          setOpen(false);
                        }}
                      >
                        {actuallyExpanded ? (
                          <KeyboardArrowLeftIcon />
                        ) : (
                          <ViewColumnIcon />
                        )}
                      </IconButton>
                    </Tooltip>
                  </Box>
                </Box>{" "}
              </Boundary>
            </Box>
          </Item>
        </>
      )}

      {queueItem.exercise && (
        <Item
          color={queueItem.exercise.parent_subject_color}
          defaultColor="secondary"
          fixedSize
          sx={{ flexDirection: "column" }}
          overlay={overlay}
        >
          <ExerciseTitle
            exercise={queueItem.exercise}
            disabled={!queueItem.enabled}
          />
        </Item>
      )}

      {queueItem.exercise && (
        <Arrow
          rule={queueItem.queue_rule}
          continue_on_redo={!!queueItem.continue_on_redo}
          isLecture={queueItem.exercise.is_lecture ? true : false}
        />
      )}
    </>
  );
};

export const QueueItem = ({
  queueItem,
  nested,
  parentId,
  collapsed,
  active = false,
  overlay = false,
  color,
}: QueueItemProps) => {
  const theme = useTheme();
  const itemColor = color ?? theme.palette.primary.main;
  return (
    <Box
      sx={{
        position: "relative",
        display: "flex",
        alignItems: "center",
        opacity: active ? 0 : queueItem.enabled ? 1 : 0.5,
      }}
    >
      {!nested && (
        <Paper
          sx={{
            opacity: overlay ? 0 : 1,
            color: darken(itemColor, 0.3),
            transition: (theme) => theme.transitions.create(["opacity"]),
            mr: -0.5,
            ml: 1,
            alignSelf: "stretch",
            borderBottomRightRadius: 0,
            borderTopRightRadius: 0,
            overflow: "hidden",
            bgcolor: lighten(itemColor, 0.1),
          }}
          elevation={1}
        >
          <ObjectButton
            edit
            icon
            color="inherit"
            name="Queue Item"
            sx={{
              height: "100%",
              borderRadius: 0,
              pl: 0,
              pr: 0.2,
              "&  .MuiSvgIcon-root": {
                fontSize: "0.75em",
                transform: "rotate(-30deg)",
              },
            }}
          >
            {(closeCallback) => (
              <QueueItemEdit
                id={queueItem.id}
                parentId={parentId}
                onCancel={closeCallback}
                onDestroy={closeCallback}
                onUpdate={closeCallback}
              />
            )}
          </ObjectButton>
        </Paper>
      )}
      <Box
        sx={{
          position: "relative",
          display: "flex",
          alignItems: "center",
        }}
      >
        <QueueItemContents
          queueItem={queueItem}
          nested={nested}
          collapsed={collapsed}
          overlay={overlay}
          active={active}
        />
      </Box>
    </Box>
  );
};

export const DraggableQueueItem = ({
  nested,
  queueItem,
  ...props
}: QueueItemProps) => {
  const { attributes, listeners, setNodeRef, transform, transition, isDragging } =
    useSortable({
      id: queueItem.id,
    });

  const style = {
    transform: CSS.Translate.toString(transform),
    transition,
    pointerEvents: isDragging ? ("none" as const) : ("auto" as const),
  };

  return nested ? (
    <div>
      <QueueItem nested={nested} queueItem={queueItem} {...props} />
    </div>
  ) : (
    <div ref={setNodeRef} style={style} {...attributes} {...listeners}>
      <QueueItem nested={nested} queueItem={queueItem} {...props} />
    </div>
  );
};
