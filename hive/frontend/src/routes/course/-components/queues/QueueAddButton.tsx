import Box from "@mui/material/Box";
import { darken, useTheme } from "@mui/material/styles";

import { ObjectButton } from "src/backend/components/ObjectButton";
import { QueueItemCreate } from "src/backend/forms/QueueItem";

export const QueueAddButton = ({
  parentId,
  order,
  color,
  dragging,
}: {
  parentId: number;
  order: number;
  color?: string;
  dragging: boolean;
}) => {
  const theme = useTheme();
  const itemColor = color ?? theme.palette.primary.main;
  return (
    <Box
      sx={{
        opacity: dragging ? 0 : 1,
        alignSelf: "stretch",
        width: "1.5em",
        color: darken(itemColor, 0.1),
        transition: theme.transitions.create(["opacity"]),
      }}
    >
      <ObjectButton
        edit={false}
        icon
        name="Queue Item"
        color="inherit"
        sx={{
          width: "100%",
          height: "100%",
          borderRadius: "5px",
          backgroundColor: itemColor,
          transition: theme.transitions.create(["color"]),
          "&:hover": { color: darken(itemColor, 0.2) },
        }}
      >
        {(closeCallback) => (
          <QueueItemCreate
            order={order}
            parentId={parentId}
            onCreate={closeCallback}
          />
        )}
      </ObjectButton>
    </Box>
  );
};
