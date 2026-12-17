import Grid from "@mui/material/Grid";
import { Formik } from "formik";

import { useManagementClassesListSuspense } from "src/backend/api/core";
import { ClassTypeEnum, LessonRuleRequest } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { ClassSelect } from "src/filters/ClassFilter";
import { QueueSelect } from "src/routes/course/-components/queues/QueueSelect";

export const LessonRuleForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  formCacheName,
  isDestroying,
  extra,
}: {
  initialValues: LessonRuleRequest;
  onSubmit: (object: LessonRuleRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  formCacheName: string;
  extra: { parent_rule?: number };
}) => {
  const { data: classrooms } = useManagementClassesListSuspense({
    type: ClassTypeEnum.Student_Group,
  });

  return (
    <Formik
      enableReinitialize
      initialValues={{
        ...initialValues,
        student_groups: initialValues.student_groups ?? [],
      }}
      onSubmit={(lessonRule, actions) => {
        onSubmit({ ...lessonRule, parent_rule: extra.parent_rule });
        actions.setSubmitting(false);
      }}
    >
      {({
        submitForm,
        isSubmitting,
        isValid,
        values,
        setFieldValue,
        errors,
        touched,
      }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          onDestroy={onDestroy}
          isDestroying={isDestroying}
          saveButtonLabel={saveButtonLabel}
          name="this Lesson Rule"
          isLoading={isLoading}
        >
          <Grid size={12}>
            <QueueSelect
              value={values.queue}
              onSet={(id) => setFieldValue("queue", id)}
              name="queue"
              label="Queue"
              errors={errors.queue}
              touched={touched.queue}
              moduleOnly
            />
          </Grid>
          <Grid size={12}>
            <ClassSelect
              objects={classrooms}
              value={classrooms.filter((classroom) =>
                values.student_groups.includes(classroom.id),
              )}
              setValue={(value) => {
                setFieldValue(
                  "student_groups",
                  value.map((classroom) => classroom.id),
                );
              }}
              name="classes"
              label="Classes"
              multiple
            />
          </Grid>
        </ObjectForm>
      )}
    </Formik>
  );
};
