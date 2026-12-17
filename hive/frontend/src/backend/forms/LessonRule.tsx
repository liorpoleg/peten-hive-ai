import {
  useScheduleLessonsRulesCreate,
  useScheduleLessonsRulesDestroy,
  useScheduleLessonsRulesPartialUpdate,
  useScheduleLessonsRulesRetrieveSuspense,
} from "src/backend/api/core";
import { LessonRule } from "src/backend/api/core.schemas";
import {
  NestedObjectCreate,
  ObjectCreateParams,
} from "src/backend/components/ObjectCreate";
import {
  NestedObjectEdit,
  ObjectEditParams,
} from "src/backend/components/ObjectEdit";

import { LessonRuleForm } from "./LessonRuleForm";

export const LessonRuleEdit = ({
  parentId,
  id,
  ...props
}: { parentId: number } & ObjectEditParams<LessonRule>) => {
  const updateMutation = useScheduleLessonsRulesPartialUpdate();
  const destroyMutation = useScheduleLessonsRulesDestroy();

  const { data } = useScheduleLessonsRulesRetrieveSuspense(parentId, id);

  return (
    <NestedObjectEdit
      queryPaths={[["api", "core", "schedule", "lessons", `${parentId}`]]}
      data={data}
      updateMutation={updateMutation}
      destroyMutation={destroyMutation}
      id={id}
      parent={{ id: parentId }}
      Form={LessonRuleForm}
      extra={{ parent_rule: data.parent_rule ?? undefined }}
      {...props}
    />
  );
};

export const LessonRuleCreate = ({
  lessonId,
  parentRuleId,
  ...props
}: { lessonId: number; parentRuleId?: number } & ObjectCreateParams<LessonRule>) => {
  const createMutation = useScheduleLessonsRulesCreate();

  return (
    <NestedObjectCreate
      parent={{
        id: lessonId,
      }}
      formCacheName=""
      queryPaths={[["api", "core", "schedule", "lessons"]]}
      initialValues={{
        student_groups: [],
        queue: null,
        parent_rule: parentRuleId ?? null,
      }}
      createMutation={createMutation}
      Form={LessonRuleForm}
      extra={{ parent_rule: parentRuleId }}
      {...props}
    />
  );
};
