import AddIcon from "@mui/icons-material/Add";
import CircleIcon from "@mui/icons-material/Circle";
import EditIcon from "@mui/icons-material/Edit";
import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import { ReactNode, useCallback, useEffect, useRef, useState } from "react";

import { useTagsListSuspense } from "src/backend/api/core";
import { Tag } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { TagCreate, TagEdit } from "src/backend/forms/Tag";
import { Boundary } from "src/components/Boundary";
import { ClosableDialog } from "src/components/ClosableDialog";
import {
  ObjectSelect,
  ObjectSelectProps,
  ObjectSelectValue,
} from "src/components/ObjectSelect";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const TagSelectWithManagement = <Multiple extends true>({
  value,
  setValue,
  ...props
}: Omit<
  ObjectSelectProps<Tag, Multiple>,
  "objects" | "objectToString" | "customRender"
>) => {
  const { data: tags } = useTagsListSuspense();

  const currentTags = useRef(tags);
  const [editTagId, setEditTagId] = useState<number | null>(null);

  const { isAdmin } = useImmutableUserData();

  const tagEditExtra = useCallback(
    (id: number) => (
      <IconButton
        color="primary"
        size="small"
        onClick={(e) => {
          e.stopPropagation();
          setEditTagId(id);
        }}
      >
        <EditIcon />
      </IconButton>
    ),
    [],
  );

  const closeEditTag = () => {
    setEditTagId(null);
  };

  useEffect(() => {
    const changedTags = tags.filter((t) => {
      const old = currentTags.current.find((cT) => cT.id == t.id);
      return !old || old.name != t.name;
    });
    if (changedTags.length) {
      const newValue = value
        .map((v) => tags.find((t) => t.id == v.id))
        .filter((t) => t !== undefined) as ObjectSelectValue<Tag, Multiple>;
      setValue(newValue);
      currentTags.current = tags;
    }
  }, [setValue, value, tags]);

  return (
    <>
      <ClosableDialog
        name="Edit Tag"
        open={editTagId !== null}
        onClose={closeEditTag}
      >
        <Boundary skeleton>
          {editTagId !== null && (
            <TagEdit
              id={editTagId}
              onDestroy={closeEditTag}
              onCancel={closeEditTag}
              onUpdate={closeEditTag}
            />
          )}
        </Boundary>
      </ClosableDialog>
      <Stack direction="row" spacing={1} alignItems="center">
        <TagSelect
          value={value}
          setValue={setValue}
          extra={isAdmin ? tagEditExtra : undefined}
          {...props}
        />
        {isAdmin && (
          <ObjectButton edit={false} icon name="Tag" customIcon={<AddIcon />}>
            {(closeCallback) => (
              <TagCreate onCreate={closeCallback} onCancel={closeCallback} />
            )}
          </ObjectButton>
        )}
      </Stack>
    </>
  );
};

export const TagSelect = <Multiple extends boolean | undefined = false>({
  extra,
  ...props
}: { extra?: (id: number) => ReactNode } & Omit<
  ObjectSelectProps<Tag, Multiple>,
  "objects" | "objectToString" | "customRender"
>) => {
  const { data: tags } = useTagsListSuspense();

  return (
    <ObjectSelect<Tag, Multiple>
      objects={tags}
      objectToString={(option) => option.name}
      iconRender={(option) => (
        <CircleIcon color="inherit" htmlColor={option.color} />
      )}
      customRender={(option) => (
        <Stack
          direction="row"
          spacing={1}
          alignItems="center"
          sx={{ width: "100%" }}
        >
          <CircleIcon color="inherit" htmlColor={option.color} />
          <Box sx={{ flex: 1 }}>{option.name}</Box>
          {extra?.(option.id)}
        </Stack>
      )}
      {...props}
    />
  );
};

export const TagIdFilter = ({
  value,
  setValue,
  label = "Tags",
}: {
  value: number[];
  setValue: (object: number[]) => void;
  label?: string;
}) => {
  const { data: tags } = useTagsListSuspense();

  return (
    <TagSelect
      value={tags.filter((t) => value.includes(t.id))}
      setValue={(value) => {
        setValue(value.map((v) => v.id));
      }}
      name="tags"
      label={label}
      multiple
    />
  );
};
