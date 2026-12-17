import {
  useHelpCreate,
  useHelpResponsesCreate,
  useHelpResponsesDestroy,
  useHelpResponsesPartialUpdate,
  useHelpResponsesRetrieveSuspense,
  useManagementUsersRetrieveSuspense,
} from "src/backend/api/core";
import {
  HelpResponse,
  HelpResponseTypeEnum,
  VisibilityEnum,
  HelpTypeEnum,
} from "src/backend/api/core.schemas";
import {
  NestedObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import {
  NestedObjectEdit,
  ObjectEditParams,
} from "src/backend/components/ObjectEdit";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { HelpResponseForm } from "./HelpResponseForm";

export const ChatResponseEdit = ({
  id,
  parentId,
  ...props
}: {
  id: number;
  parentId: number;
} & ObjectEditParams<HelpResponse>) => {
  const updateMutation = useHelpResponsesPartialUpdate();
  const destroyMutation = useHelpResponsesDestroy();

  const { data } = useHelpResponsesRetrieveSuspense(parentId, id);
  const { data: user } = useManagementUsersRetrieveSuspense(data.user);

  return (
    <NestedObjectEdit
      queryPath={["api", "core", "help"]}
      id={id}
      parent={{
        id: parentId,
      }}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={HelpResponseForm}
      updateButtonLabel="Update"
      extra={{
        types: [HelpResponseTypeEnum.Comment],
        extraTypes: [HelpResponseTypeEnum.Open, HelpResponseTypeEnum.Resolve],
        isCreating: false,
        userClearance: user.clearance,
      }}
      {...props}
    />
  );
};

export const ChatResponseCreate = ({
  parentId,
  userId,
  title = "",
  helpVisibility,
  helpType,
  exercise,
  ...props
}: {
  parentId?: number;
  userId?: number;
  helpType?: HelpTypeEnum;
  title?: string;
  exercise?: number;
  helpVisibility?: VisibilityEnum;
} & ObjectCreateParams<HelpResponse>) => {
  const createMutation = useHelpResponsesCreate();
  const parentMutation = useHelpCreate();
  const { id } = useImmutableUserData();
  return (
    <NestedObjectCreate
      formCacheName={`${parentId ?? "new"}_help_response`}
      queryPath={["api", "core", "help"]}
      initialValues={{
        file: null,
        file_name: "",
        contents: "",
        hide_checker_name: false,
        segel_only: false,
        response_type: HelpResponseTypeEnum.Comment,
        dear_student: false,
      }}
      parent={{
        id: parentId,
        mutation: parentMutation,
        request: {
          help_type: helpType ?? HelpTypeEnum.Error,
          exercise_id:
            exercise && helpType == HelpTypeEnum.Exercise ? exercise : null,
          user: userId ?? id,
          title,
          visibility: helpVisibility,
        },
      }}
      createMutation={createMutation}
      Form={HelpResponseForm}
      createButtonLabel={parentId ? "Respond" : "Create"}
      extra={{
        types: [HelpResponseTypeEnum.Comment],
        extraTypes: [HelpResponseTypeEnum.Open, HelpResponseTypeEnum.Resolve],
        isCreating: true,
      }}
      {...props}
    />
  );
};
