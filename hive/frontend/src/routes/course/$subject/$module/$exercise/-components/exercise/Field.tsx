import { useSortable } from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import ContentCopyIcon from "@mui/icons-material/ContentCopy";
import DragIndicatorIcon from "@mui/icons-material/DragIndicator";
import Typography from "@mui/material/Typography";

import { ObjectButton } from "src/backend/components/ObjectButton";
import { DuplicateFieldCreate } from "src/backend/forms/DuplicateField";
import { FieldEdit } from "src/backend/forms/Field";
import { TitleStack } from "src/components/TitleStack";

export const Field = ({
  id,
  name,
  exerciseId,
  faded = false,
}: {
  id: number;
  name: string;
  exerciseId: number;
  faded?: boolean;
}) => {
  const { attributes, listeners, setNodeRef, transform, transition } = useSortable({
    id,
  });

  const style = {
    transform: CSS.Translate.toString(transform),
    transition,
  };

  return (
    <div style={style} ref={setNodeRef}>
      <TitleStack sx={{ opacity: faded ? 0.2 : 1 }}>
        <div {...attributes} {...listeners} style={{ display: "flex" }}>
          <DragIndicatorIcon />
        </div>
        <Typography variant="h5">{name}</Typography>
        <ObjectButton edit icon name="Field">
          {(closeCallback) => (
            <FieldEdit
              parentId={exerciseId}
              id={id}
              onUpdate={closeCallback}
              onCancel={closeCallback}
              onDestroy={closeCallback}
            />
          )}
        </ObjectButton>
        <ObjectButton
          edit={false}
          icon
          name="Duplicate Field"
          customIcon={<ContentCopyIcon />}
          customTitle="Duplicate Field"
        >
          {(closeCallback) => (
            <DuplicateFieldCreate
              parentId={exerciseId}
              id={id}
              onCancel={closeCallback}
              onUpdate={closeCallback}
            />
          )}
        </ObjectButton>
      </TitleStack>
    </div>
  );
};
