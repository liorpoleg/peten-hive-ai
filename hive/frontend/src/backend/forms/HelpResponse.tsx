import {
  useHelpBulkRespondCreate,
  useHelpCreate,
  useHelpResponsesCreate,
  useHelpResponsesDestroy,
  useHelpResponsesPartialUpdate,
  useHelpResponsesRetrieveSuspense,
  useManagementUsersRetrieveSuspense,
} from "src/backend/api/core";
import {
  GenderEnum,
  HelpBulkRespondCreateParams,
  HelpResponse,
  HelpResponseTypeEnum,
  HelpTypeEnum,
} from "src/backend/api/core.schemas";
import {
  BulkObjectCreate,
  NestedObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import {
  NestedObjectEdit,
  ObjectEditParams,
} from "src/backend/components/ObjectEdit";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

import { HelpResponseForm } from "./HelpResponseForm";

export const HelpResponseEdit = ({
  id,
  parentId,
  gender,
  ...props
}: {
  parentId: number;
  gender?: GenderEnum;
} & ObjectEditParams<HelpResponse>) => {
  const updateMutation = useHelpResponsesPartialUpdate();
  const destroyMutation = useHelpResponsesDestroy();

  const { data } = useHelpResponsesRetrieveSuspense(parentId, id);
  const { data: user } = useManagementUsersRetrieveSuspense(data.user);

  return (
    <NestedObjectEdit
      queryPath={["api", "core", "help"]}
      parent={{
        id: parentId,
      }}
      id={id}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      Form={HelpResponseForm}
      updateButtonLabel="Update"
      extra={{
        types: [HelpResponseTypeEnum.Open, HelpResponseTypeEnum.Resolve],
        isCreating: false,
        userClearance: user.clearance,
        parentId,
        gender,
      }}
      {...props}
    />
  );
};

export const HelpResponseCreate = ({
  parentId,
  userId,
  helpType,
  title = "",
  exercise,
  gender,
  aiDraftEligible = false,
  ...props
}: {
  parentId?: number;
  userId?: number;
  title?: string;
  helpType?: HelpTypeEnum;
  exercise?: number;
  gender?: GenderEnum;
  aiDraftEligible?: boolean;
} & ObjectCreateParams<HelpResponse>) => {
  const createMutation = useHelpResponsesCreate();
  const parentMutation = useHelpCreate();

  const { isChecker, id } = useImmutableUserData();
  return (
    <NestedObjectCreate
      formCacheName={`${parentId ?? "new"}_help_response`}
      queryPath={["api", "core", "help"]}
      initialValues={{
        file: null,
        file_name: "",
        contents: "",
        hide_checker_name: true,
        segel_only: false,
        response_type: isChecker
          ? HelpResponseTypeEnum.Resolve
          : HelpResponseTypeEnum.Open,
        dear_student:
          import.meta.env.HIVE_DEAR_STUDENT_DEFAULT == "True" ? true : false,
      }}
      parent={{
        id: parentId,
        mutation: parentMutation,
        request: {
          help_type: helpType ?? "Error",
          title,
          exercise_id: exercise && helpType == "Exercise" ? exercise : null,
          user: userId ?? id,
        },
      }}
      createMutation={createMutation}
      Form={HelpResponseForm}
      createButtonLabel={parentId ? "Respond" : "Ask"}
      extra={{
        types:
          isChecker || parentId
            ? [HelpResponseTypeEnum.Open, HelpResponseTypeEnum.Resolve]
            : [HelpResponseTypeEnum.Open],
        isCreating: true,
        parentId,
        gender,
        aiDraftEligible,
      }}
      {...props}
    />
  );
};

export const BulkHelpResponseCreate = ({
  params,
  ...props
}: { params: HelpBulkRespondCreateParams } & ObjectCreateParams<HelpResponse[]>) => {
  const createMutation = useHelpBulkRespondCreate();
  const { isChecker } = useImmutableUserData();
  return (
    <BulkObjectCreate
      formCacheName="bulk_help_response"
      queryPath={["api", "core", "help"]}
      initialValues={{
        file: null,
        file_name: "",
        contents: "",
        hide_checker_name: true,
        segel_only: false,
        response_type: isChecker
          ? HelpResponseTypeEnum.Resolve
          : HelpResponseTypeEnum.Open,
        dear_student:
          import.meta.env.HIVE_DEAR_STUDENT_DEFAULT == "True" ? true : false,
      }}
      createMutation={createMutation}
      Form={HelpResponseForm}
      createButtonLabel="Bulk Respond"
      params={params}
      extra={{
        types: [HelpResponseTypeEnum.Open, HelpResponseTypeEnum.Resolve],
        isCreating: true,
      }}
      {...props}
    />
  );
};
