import HelpIcon from "@mui/icons-material/Help";
import Grid from "@mui/material/Grid";
import MenuItem from "@mui/material/MenuItem";
import Tooltip from "@mui/material/Tooltip";
import Box from "@mui/system/Box";
import { Field, Formik } from "formik";
import { CheckboxWithLabel, Select, TextField } from "formik-mui";

import { useManagementClassesListSuspense } from "src/backend/api/core";
import { Class, CourseUserRequest, StatusEnum } from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { SyntaxHighlightedField } from "src/components/SyntaxHighlightedField";
import { TitleStack } from "src/components/TitleStack";
import { ClassSelect } from "src/filters/ClassFilter";
import { QueueSelect } from "src/routes/course/-components/queues/QueueSelect";

export const UserMentorForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  formCacheName,
}: {
  initialValues: CourseUserRequest;
  onSubmit: (object: CourseUserRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  formCacheName: string;
}) => {
  const { data: classes } = useManagementClassesListSuspense();

  return (
    <Formik
      enableReinitialize
      initialValues={{
        ...initialValues,
        classes: initialValues.classes
          ? initialValues.classes.reduce<Class[]>((classrooms, currentClass) => {
              const classroom = classes.find((c) => c.id == currentClass);
              if (classroom) return [...classrooms, classroom];
              return classrooms;
            }, [])
          : [],
      }}
      onSubmit={(response, actions) => {
        onSubmit({
          ...response,
          queue: response.queue == 0 ? null : response.queue,
          user_queue: response.user_queue == 0 ? null : response.user_queue,
          override_queue:
            response.override_queue == 0 ? null : response.override_queue,
          classes: response.classes.map((c: Class) => c.id),
        });
        actions.setSubmitting(false);
      }}
    >
      {({
        submitForm,
        isSubmitting,
        isValid,
        touched,
        errors,
        values,
        setFieldValue,
      }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          saveButtonLabel={saveButtonLabel}
          name={`${initialValues.first_name ?? ""} ${initialValues.last_name ?? ""}`}
          isLoading={isLoading}
        >
          <Grid size={12}>
            <Field
              required
              component={Select}
              name="status"
              label="Status"
              formControl={{ sx: { width: "100%" } }}
            >
              {Object.values(StatusEnum).map((status: StatusEnum) => (
                <MenuItem key={status} value={status}>
                  {status}
                </MenuItem>
              ))}
            </Field>
          </Grid>
          <Grid size={12}>
            <QueueSelect
              value={values.override_queue}
              onSet={(id) => setFieldValue("override_queue", id)}
              name="override_queue"
              label="Override Queue - If Set, Class & User Queue Are Used After It (Only If They're Not Disabled)"
              errors={errors.override_queue}
              touched={touched.override_queue}
              userDisplayName={`${values.number ?? ""} - ${values.first_name ?? ""} ${values.last_name ?? ""}`}
              showUserQueuesFirst
            />
          </Grid>
          <Grid container size={12} alignItems="center">
            <Grid
              size={9}
              sx={{
                opacity: values.disable_queue && values.override_queue ? 0.5 : 1,
              }}
            >
              <QueueSelect
                value={values.queue}
                onSet={(id) => setFieldValue("queue", id)}
                name="queue"
                label="Class Queue"
                errors={errors.queue}
                touched={touched.queue}
              />
            </Grid>
            <Grid size={3} pl={3}>
              <Field
                component={CheckboxWithLabel}
                disabled={!values.override_queue}
                Label={{
                  label: (
                    <Tooltip
                      title={`Disable class queue.\n
                        If class queue is disabled and the override queue "ends", the class queue won't be used to calculate new assignments.
                        This is possible only when override queue is set.`}
                    >
                      <Box>
                        <TitleStack>
                          <Box>Disable Class Queue</Box>
                          <HelpIcon />
                        </TitleStack>
                      </Box>
                    </Tooltip>
                  ),
                }}
                name="disable_queue"
                type="checkbox"
              />
            </Grid>
          </Grid>
          <Grid container size={12} alignItems="center">
            <Grid
              size={9}
              sx={{
                opacity:
                  values.disable_user_queue && values.override_queue ? 0.5 : 1,
              }}
            >
              <QueueSelect
                value={values.user_queue}
                onSet={(id) => setFieldValue("user_queue", id)}
                name="user_queue"
                label="User Queue"
                errors={errors.user_queue}
                touched={touched.user_queue}
                userDisplayName={`${values.number ?? ""} - ${values.first_name ?? ""} ${values.last_name ?? ""}`}
                showUserQueuesFirst
              />
            </Grid>
            <Grid size={3} pl={3}>
              <Field
                component={CheckboxWithLabel}
                disabled={!values.override_queue}
                Label={{
                  label: (
                    <Tooltip
                      title={`Disable user queue.\n
                        If user queue is disabled and the override queue "ends", the user queue won't be used to calculate new assignments.
                        This is possible only when override queue is set.`}
                    >
                      <Box>
                        <TitleStack>
                          <Box>Disable User Queue</Box>
                          <HelpIcon />
                        </TitleStack>
                      </Box>
                    </Tooltip>
                  ),
                }}
                name="disable_user_queue"
                type="checkbox"
              />
            </Grid>
          </Grid>
          <Grid size={12}>
            <ClassSelect
              objects={classes}
              value={values.classes}
              setValue={(value) => setFieldValue("classes", value)}
              name="classes"
              label="Classes"
              multiple
              errors={errors.classes}
              touched={touched.classes}
            />
          </Grid>
          <Grid size={12}>
            <SyntaxHighlightedField
              language="markdown"
              name="checkers_brief"
              label="Checker's Brief"
              multiline
              minRows={5}
              fullWidth
              value={values.checkers_brief}
              component={TextField}
            />
          </Grid>
        </ObjectForm>
      )}
    </Formik>
  );
};
