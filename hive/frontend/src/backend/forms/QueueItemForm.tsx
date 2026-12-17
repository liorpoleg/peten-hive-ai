import AppsIcon from "@mui/icons-material/Apps";
import AssignmentIcon from "@mui/icons-material/Assignment";
import ViewColumnIcon from "@mui/icons-material/ViewColumn";
import Breadcrumbs from "@mui/material/Breadcrumbs";
import Button from "@mui/material/Button";
import FormControlLabel from "@mui/material/FormControlLabel";
import FormGroup from "@mui/material/FormGroup";
import Grid from "@mui/material/Grid";
import MenuItem from "@mui/material/MenuItem";
import Stack from "@mui/material/Stack";
import { useQueryClient } from "@tanstack/react-query";
import { Field, Formik } from "formik";
import { Select, Switch } from "formik-mui";
import * as Yup from "yup";

import {
  useCourseExercisesListSuspense,
  useCourseModulesListSuspense,
  useCourseSubjectsListSuspense,
  useQueuesItemsExpandCreate,
  useQueuesListSuspense,
  useQueuesRetrieveSuspense,
} from "src/backend/api/core";
import {
  Exercise,
  Module,
  PatchedQueueItemRequest,
  Queue,
  QueueItem,
  QueueItemRequest,
  QueueRuleEnum,
  Subject,
  Tag,
} from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { ObjectSelect } from "src/components/ObjectSelect";
import { TagSelect } from "src/filters/TagFilter";

const queuesToQueueable = (queues: Queue[], path: string) =>
  queues.map((q) => ({
    path: q.user_name ?? path,
    name: q.name,
    set_nested_queue_id: q.id,
    set_exercise_id: null,
    set_module_id: null,
    id: q.id * 3,
  }));

const exercisesToQueueable = (exercises: Exercise[], path: string) =>
  exercises.map((e) => ({
    path,
    name: `${e.order} - ${e.name}`,
    set_nested_queue_id: null,
    set_exercise_id: e.id,
    set_module_id: null,
    id: e.id * 3 + 1,
  }));

const modulesToQueueable = (
  creating: boolean,
  modules: Module[],
  queues: Queue[],
  exercises: Exercise[],
  subjectPath: string,
) =>
  modules
    .map((module) => {
      const path = `${subjectPath} / ${module.order} - ${module.name}`;
      const childExercises = exercises.filter((e) => e.parent_module == module.id);
      const childQueues = queues.filter((q) => q.module == module.id);
      return [
        ...(creating
          ? [
              {
                path: subjectPath,
                name: `${module.order} - ${module.name}`,
                set_nested_queue_id: null,
                set_exercise_id: null,
                set_module_id: module.id,
                id: module.id * 3 + 2,
              },
            ]
          : []),
        ...queuesToQueueable(childQueues, path),
        ...exercisesToQueueable(childExercises, path),
      ];
    })
    .flat();

const subjectsToQueueable = (
  creating: boolean,
  subjects: Subject[],
  queues: Queue[],
  exercises: Exercise[],
  modules: Module[],
) =>
  subjects
    .map((subject) => {
      const path = `${subject.symbol}. ${subject.name}`;
      const childModules = modules.filter((m) => m.parent_subject == subject.id);
      return [
        ...modulesToQueueable(creating, childModules, queues, exercises, path),
      ];
    })
    .flat();

const useQueueables = (creating: boolean, parentQueue: Queue) => {
  const { data: subjects } = useCourseSubjectsListSuspense();

  const { data: modules } = useCourseModulesListSuspense();

  const { data: exercises } = useCourseExercisesListSuspense();

  const { data: queues } = useQueuesListSuspense({
    module__isnull: parentQueue.module ? false : undefined,
  });

  return [
    ...queuesToQueueable(
      queues.filter((q) => q.user),
      "",
    ),
    ...subjectsToQueueable(creating, subjects, queues, exercises, modules),
  ];
};

interface QueueItemFormProps {
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  isCreating?: boolean;
  extra: { parent: number; id: number; order: number };
  formCacheName: string;
}

export const QueueItemForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  isDestroying,
  isCreating,
  extra,
  formCacheName,
}: {
  initialValues: QueueItemRequest;
  onSubmit: (object: QueueItemRequest) => void;
} & QueueItemFormProps) => {
  const { data: parentQueue } = useQueuesRetrieveSuspense(extra.parent);

  const queueables = useQueueables(isCreating ?? false, parentQueue);

  const validationSchema = Yup.object({
    queue_rule: Yup.string().required("Please set rule"),
    item: Yup.object().nullable().required("Please specify an item"),
  });

  const initialData = initialValues as unknown as QueueItem;

  const mutation = useQueuesItemsExpandCreate();

  const initialItem = queueables.find(
    (item) =>
      (initialData.nested_queue &&
        item.set_nested_queue_id == initialData.nested_queue.id) ??
      (initialData.exercise && item.set_exercise_id == initialData.exercise.id),
  );

  const queryClient = useQueryClient();

  return (
    <Formik
      enableReinitialize
      initialValues={{ ...initialValues, item: initialItem, set_tags: [] as Tag[] }}
      validationSchema={validationSchema}
      onSubmit={(data, actions) => {
        onSubmit({
          order: extra.order,
          queue_rule: data.queue_rule,
          set_nested_queue_id: data.item ? data.item.set_nested_queue_id : null,
          set_exercise_id: data.item ? data.item.set_exercise_id : null,
          set_module_id: data.item ? data.item.set_module_id : null,
          continue_on_redo: data.continue_on_redo,
          enabled: data.enabled,
          set_tags_id:
            isCreating && data.item?.set_module_id
              ? data.set_tags.map((t) => t.id)
              : [],
        });
        actions.setSubmitting(false);
      }}
    >
      {({
        submitForm,
        isSubmitting,
        isValid,
        values,
        errors,
        touched,
        setFieldValue,
      }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          onDestroy={onDestroy}
          isDestroying={isDestroying}
          saveButtonLabel={saveButtonLabel}
          name="this QueueItem"
          isLoading={isLoading}
          customButtons={
            !isCreating && (initialValues as unknown as QueueItem).nested_queue ? (
              <Grid size="grow">
                <Button
                  color="secondary"
                  variant="contained"
                  sx={{ width: "100%" }}
                  onClick={() => {
                    mutation.mutate(
                      {
                        id: extra.id,
                        parentId: extra.parent,
                      },
                      {
                        onSuccess: () => {
                          queryClient.invalidateQueries({
                            queryKey: ["api", "core", "queues", `${extra.parent}`],
                          });
                          if (onCancel) onCancel();
                        },
                      },
                    );
                  }}
                >
                  Expand
                </Button>
              </Grid>
            ) : undefined
          }
        >
          <Grid size={12}>
            <ObjectSelect
              objects={queueables}
              objectToString={(option) =>
                option.path ? `${option.path} / ${option.name}` : option.name
              }
              value={values.item ?? null}
              setValue={(value) => setFieldValue("item", value)}
              name="item"
              label="Item"
              required
              errors={errors.item}
              touched={touched.item}
              customRender={(item) => {
                const pathElements = item.path ? item.path.split("/") : [];
                return (
                  <Breadcrumbs dir="auto">
                    {pathElements.map((n: string) => (
                      <span key={n} dir="auto">
                        {n}
                      </span>
                    ))}
                    <span dir="ltr" style={{ fontWeight: "bold" }}>
                      <Stack
                        sx={{ width: "100%" }}
                        spacing={2}
                        justifyContent="center"
                        direction="row"
                      >
                        <span dir="auto">{item.name}</span>
                        {item.set_exercise_id && <AssignmentIcon />}
                        {item.set_nested_queue_id && <ViewColumnIcon />}
                        {item.set_module_id && <AppsIcon />}
                      </Stack>
                    </span>
                  </Breadcrumbs>
                );
              }}
            />
          </Grid>
          {values.item?.set_module_id && (
            <Grid size={12}>
              <TagSelect
                name="set_tags"
                value={values.set_tags}
                setValue={(value) => setFieldValue("set_tags", value)}
                label="Filter Tags"
                multiple
              />
            </Grid>
          )}
          {values.item &&
            (values.item.set_exercise_id ?? values.item.set_module_id) && (
              <>
                <Grid size={values.queue_rule != QueueRuleEnum.Choose ? 9 : 12}>
                  <Field
                    component={Select}
                    name="queue_rule"
                    label="Rule"
                    formControl={{
                      sx: { width: "100%" },
                      required: true,
                    }}
                  >
                    {Object.values(QueueRuleEnum).map((rule) => (
                      <MenuItem value={rule} key={rule}>
                        {rule}
                      </MenuItem>
                    ))}
                  </Field>
                </Grid>

                {values.queue_rule != QueueRuleEnum.Choose && (
                  <Grid size={3}>
                    <FormControlLabel
                      control={
                        <Field
                          component={Switch}
                          type="checkbox"
                          name="continue_on_redo"
                        />
                      }
                      label="Continue On Redo"
                    />
                  </Grid>
                )}
              </>
            )}
          {values.queue_rule == QueueRuleEnum.Choose && (
            <Grid size={12} sx={{ fontStyle: "italic" }}>
              Note: It is recommended not to place Wait items after Choose items, as
              they will added to the choices according to the previous item&apos;s
              rule.
            </Grid>
          )}

          <Grid size={12}>
            <FormGroup>
              <FormControlLabel
                control={<Field component={Switch} type="checkbox" name="enabled" />}
                label="Enabled"
              />
            </FormGroup>
          </Grid>
        </ObjectForm>
      )}
    </Formik>
  );
};

// Hack to calm down TS
// this is needed because PatchedQueueItemRequest and QueueItemRequest are not compatible
// to allow setting module as queue item
export const QueueItemUpdateForm = ({
  initialValues,
  onSubmit,
  ...props
}: {
  initialValues: PatchedQueueItemRequest;
  onSubmit: (object: PatchedQueueItemRequest) => void;
} & QueueItemFormProps) => (
  <QueueItemForm
    initialValues={initialValues as QueueItemRequest}
    onSubmit={onSubmit as (queueItem: QueueItemRequest) => void}
    {...props}
  />
);
