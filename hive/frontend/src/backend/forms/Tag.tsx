import {
  useTagsCreate,
  useTagsDestroy,
  useTagsPartialUpdate,
  useTagsRetrieveSuspense,
} from "src/backend/api/core";
import { Tag } from "src/backend/api/core.schemas";
import {
  ObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import { ObjectEdit, ObjectEditParams } from "src/backend/components/ObjectEdit";

import { TagForm } from "./TagForm";

export const TagEdit = ({ id, ...props }: ObjectEditParams<Tag>) => {
  const updateMutation = useTagsPartialUpdate();
  const destroyMutation = useTagsDestroy();

  const { data } = useTagsRetrieveSuspense(id);

  return (
    <ObjectEdit
      queryPaths={[
        ["api", "core", "tags"],
        ["api", "core", "course", "exercises"],
      ]}
      id={id}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={TagForm}
      extra={undefined}
      {...props}
    />
  );
};

export const TagCreate = ({ ...props }: ObjectCreateParams<Tag>) => {
  const createMutation = useTagsCreate();

  return (
    <ObjectCreate
      formCacheName="tag"
      queryPaths={[
        ["api", "core", "tags"],
        ["api", "core", "course", "exercises"],
      ]}
      initialValues={{ name: "", color: "#b0b0b0" }}
      createMutation={createMutation}
      Form={TagForm}
      extra={undefined}
      {...props}
    />
  );
};
