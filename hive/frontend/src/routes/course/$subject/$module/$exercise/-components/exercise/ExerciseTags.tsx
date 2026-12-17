import Chip from "@mui/material/Chip";

import { useTagsListSuspense } from "src/backend/api/core";

export const ExerciseTags = ({ tagNames }: { tagNames: string[] }) => {
  const { data: tags } = useTagsListSuspense();
  return (
    <>
      {tagNames.map((t) => {
        const tag = tags.find((tag) => tag.name == t);
        if (!tag) return null;
        return (
          <Chip
            size="small"
            key={tag.name}
            label={tag.name}
            sx={{ background: tag.color }}
          />
        );
      })}
    </>
  );
};
