import {
  DndContext,
  useSensors,
  useSensor,
  PointerSensor,
  KeyboardSensor,
} from "@dnd-kit/core";
import { restrictToParentElement } from "@dnd-kit/modifiers";
import {
  SortableContext,
  verticalListSortingStrategy,
  sortableKeyboardCoordinates,
  useSortable,
} from "@dnd-kit/sortable";
import { CSS } from "@dnd-kit/utilities";
import AddCircleIcon from "@mui/icons-material/AddCircle";
import DragIndicatorIcon from "@mui/icons-material/DragIndicator";
import RemoveCircleIcon from "@mui/icons-material/RemoveCircle";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Grid from "@mui/material/Grid";
import IconButton from "@mui/material/IconButton";
import MenuItem from "@mui/material/MenuItem";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { Field, Formik, FieldArray } from "formik";
import { CheckboxWithLabel, Select, TextField } from "formik-mui";
import { ChangeEvent } from "react";
import * as Yup from "yup";

import { useManagementClassesListSuspense } from "src/backend/api/core";
import {
  AssignmentResponseTypeEnum,
  ClassTypeEnum,
  FormFieldRequest,
  FormFieldTypeEnum,
} from "src/backend/api/core.schemas";
import { ObjectForm } from "src/backend/components/ObjectForm";
import { SyntaxHighlightedField } from "src/components/SyntaxHighlightedField";
import { TitleStack } from "src/components/TitleStack";
import { ClassSelect } from "src/filters/ClassFilter";
import { AssignmentStatusIcon } from "src/routes/course/-components/assignments/AssignmentStatusIcon";

const SortableChoice = ({
  id,
  index,
  removeChoice,
}: {
  id: number;
  index: number;
  removeChoice: () => void;
}) => {
  const { attributes, listeners, setNodeRef, transform, transition } = useSortable({
    id,
  });

  const style = {
    transform: CSS.Translate.toString(transform),
    transition,
    width: "100%",
    display: "flex",
    alignItems: "center",
  };

  return (
    <div style={style} ref={setNodeRef}>
      <div {...attributes} {...listeners}>
        <DragIndicatorIcon />
      </div>
      <Field
        component={TextField}
        type="text"
        label={`Choice #${index + 1}`}
        name={`choices.${index}.value`}
        fullWidth
      />
      <IconButton color="error" onClick={removeChoice}>
        <RemoveCircleIcon />
      </IconButton>
    </div>
  );
};

export const FieldForm = ({
  initialValues,
  onSubmit,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  formCacheName,
  isDestroying,
}: {
  initialValues: FormFieldRequest;
  onSubmit: (object: FormFieldRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  formCacheName: string;
}) => {
  const { data: groups } = useManagementClassesListSuspense({
    type: ClassTypeEnum.Student_Group,
  });

  const validationSchema = Yup.object().shape({
    name: Yup.string().required("Please specify field name"),
    lower_limit: Yup.number()
      .typeError("Lower limit must be a whole number")
      .integer("Lower limit must be a whole number")
      .nullable(),

    upper_limit: Yup.number()
      .typeError("Upper limit must be a whole number")
      .integer("Upper limit must be a whole number")
      .nullable()
      .when("lower_limit", (lower_limit) =>
        lower_limit[0]
          ? Yup.number().moreThan(
              Yup.ref("lower_limit"),
              "Upper limit must be greater than lower limit",
            )
          : Yup.number(),
      ),
  });

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: {
        distance: 1,
      },
    }),
    useSensor(KeyboardSensor, {
      coordinateGetter: sortableKeyboardCoordinates,
    }),
  );

  return (
    <Formik
      enableReinitialize
      initialValues={{
        ...initialValues,
        choices: initialValues.choices
          ? initialValues.choices.map((c, i) => ({ id: i + 1, value: c }))
          : [],
        metadata: JSON.stringify(initialValues.metadata, null, 2),
        lower_limit: initialValues.lower_limit ?? "",
        upper_limit: initialValues.upper_limit ?? "",
        groups: initialValues.groups ?? null,
      }}
      validationSchema={validationSchema}
      onSubmit={(field, actions) => {
        onSubmit({
          ...field,
          choices:
            field.type == FormFieldTypeEnum.multiple ||
            field.type == FormFieldTypeEnum.multiResponse
              ? field.choices.map((c) => c.value)
              : [],
          upper_limit:
            field.type == FormFieldTypeEnum.number &&
            typeof field.upper_limit == "number"
              ? field.upper_limit
              : field.type == FormFieldTypeEnum.multiple ||
                  field.type == FormFieldTypeEnum.multiResponse
                ? field.choices.length - 1
                : null,
          lower_limit:
            field.type == FormFieldTypeEnum.number &&
            typeof field.lower_limit == "number"
              ? field.lower_limit
              : field.type == FormFieldTypeEnum.multiple ||
                  field.type == FormFieldTypeEnum.multiResponse
                ? 0
                : null,
          metadata: field.metadata ? JSON.parse(field.metadata) : {},
          groups: field.groups ?? [],
        });
        actions.setSubmitting(false);
      }}
    >
      {({ submitForm, isSubmitting, isValid, setFieldValue, values }) => (
        <ObjectForm
          formCacheName={formCacheName}
          submitForm={submitForm}
          enabled={!isSubmitting && isValid}
          onCancel={onCancel}
          onDestroy={onDestroy}
          isDestroying={isDestroying}
          saveButtonLabel={saveButtonLabel}
          name={initialValues.name}
          isLoading={isLoading}
        >
          <Grid size={12}>
            <Field
              required
              component={TextField}
              name="name"
              label="Name"
              sx={{ width: "100%" }}
            />
          </Grid>

          <Grid size={12}>
            <SyntaxHighlightedField
              language="markdown"
              component={TextField}
              name="description"
              label="Description"
              sx={{ width: "100%" }}
              multiline
              minRows={2}
              value={values.description}
            />
          </Grid>

          <Grid size={12}>
            <SyntaxHighlightedField
              language="json"
              validate={(value: string) => {
                if (!value) return;
                try {
                  JSON.parse(value);
                } catch {
                  return "Data must be a valid JSON object";
                }
              }}
              component={TextField}
              name="metadata"
              label="Metadata"
              sx={{ width: "100%" }}
              multiline
              minRows={2}
              value={values.metadata}
            />
          </Grid>

          <Grid size={values.staff_responses ? 7 : 12}>
            <Tooltip
              title={
                <>
                  Staff will fill out this field for their responses:
                  <br />
                  AutoCheck, Done, Redo and Comment
                </>
              }
            >
              <span>
                <Field
                  component={CheckboxWithLabel}
                  Label={{
                    label: (
                      <TitleStack>
                        <Typography>Staff Responses</Typography>
                        <AssignmentStatusIcon
                          status={AssignmentResponseTypeEnum.AutoCheck}
                        />
                        <AssignmentStatusIcon
                          status={AssignmentResponseTypeEnum.Done}
                        />
                        <AssignmentStatusIcon
                          status={AssignmentResponseTypeEnum.Redo}
                        />
                        <AssignmentStatusIcon
                          status={AssignmentResponseTypeEnum.Comment}
                        />
                      </TitleStack>
                    ),
                  }}
                  name="staff_responses"
                  type="checkbox"
                  onChange={(e: ChangeEvent<HTMLInputElement>) => {
                    const staff_responses = e.target.checked;
                    setFieldValue("staff_responses", staff_responses);
                    if (!staff_responses) {
                      setFieldValue("hanich_responses", true);
                      setFieldValue("segel_only", false);
                    }
                  }}
                />
              </span>
            </Tooltip>
          </Grid>
          {values.staff_responses && (
            <Grid size={5}>
              <Tooltip title="If checked, students viewing a staff response will not see this field">
                <span>
                  <Field
                    component={CheckboxWithLabel}
                    Label={{
                      label: "Hide From Students",
                    }}
                    name="segel_only"
                    type="checkbox"
                    onChange={(e: ChangeEvent<HTMLInputElement>) => {
                      const is_segel = e.target.checked;
                      setFieldValue("segel_only", is_segel);
                      if (is_segel) {
                        setFieldValue("groups", []);
                        setFieldValue("hanich_responses", false);
                        setFieldValue("staff_responses", true);
                      }
                    }}
                  />
                </span>
              </Tooltip>
            </Grid>
          )}
          {!values.segel_only && (
            <Grid size={12}>
              <Tooltip
                title={
                  <>
                    Students will fill out this field for their responses:
                    <br />
                    Submission, Work In Progress and Comment
                  </>
                }
              >
                <span>
                  <Field
                    component={CheckboxWithLabel}
                    Label={{
                      label: (
                        <TitleStack>
                          <Typography>Student Responses</Typography>
                          <AssignmentStatusIcon
                            status={AssignmentResponseTypeEnum.Submission}
                          />
                          <AssignmentStatusIcon
                            status={AssignmentResponseTypeEnum.Work_In_Progress}
                          />
                          <AssignmentStatusIcon
                            status={AssignmentResponseTypeEnum.Comment}
                          />
                        </TitleStack>
                      ),
                    }}
                    name="hanich_responses"
                    type="checkbox"
                    onChange={(e: ChangeEvent<HTMLInputElement>) => {
                      const hanich_responses = e.target.checked;
                      setFieldValue("hanich_responses", hanich_responses);
                      if (hanich_responses) {
                        setFieldValue("segel_only", false);
                      } else {
                        setFieldValue("staff_responses", true);
                        setFieldValue("groups", []);
                      }
                    }}
                  />
                </span>
              </Tooltip>
            </Grid>
          )}

          <Grid size={3}>
            <Tooltip title="If unchecked, this field will appear as a title and description in the form, without any content">
              <span>
                <Field
                  component={CheckboxWithLabel}
                  Label={{
                    label: "Has Value",
                  }}
                  name="has_value"
                  type="checkbox"
                />
              </span>
            </Tooltip>
          </Grid>

          {values.has_value && (
            <>
              <Grid size={3}>
                <Field
                  component={CheckboxWithLabel}
                  Label={{
                    label: "Required",
                  }}
                  name="required"
                  type="checkbox"
                />
              </Grid>

              <Grid size={6}>
                <Field
                  component={Select}
                  name="type"
                  label="Type"
                  formControl={{
                    sx: { width: "100%" },
                    required: true,
                  }}
                >
                  {[
                    [FormFieldTypeEnum.text, "Text"],
                    [FormFieldTypeEnum.number, "Numeric"],
                    [FormFieldTypeEnum.multiple, "Single Choice"],
                    [FormFieldTypeEnum.multiResponse, "Multiple Choice"],
                  ].map((type) => (
                    <MenuItem key={type[0]} value={type[0]}>
                      {type[1]}
                    </MenuItem>
                  ))}
                </Field>
              </Grid>
            </>
          )}

          {values.has_value &&
            (values.type == FormFieldTypeEnum.multiple ||
              values.type == FormFieldTypeEnum.multiResponse) && (
              <FieldArray name="choices">
                {(arrayHelpers) => (
                  <>
                    <DndContext
                      modifiers={[restrictToParentElement]}
                      sensors={sensors}
                      onDragEnd={(e) => {
                        const { active, over } = e;

                        if (active.id !== over?.id) {
                          const oldIndex = values.choices.findIndex(
                            (choice) => choice.id === active.id,
                          );
                          const newIndex = values.choices.findIndex(
                            (choice) => choice.id === over?.id,
                          );
                          arrayHelpers.move(oldIndex, newIndex);
                        }
                      }}
                    >
                      <SortableContext
                        items={values.choices}
                        strategy={verticalListSortingStrategy}
                      >
                        {values.choices.map((choice, i) => (
                          <SortableChoice
                            key={choice.id}
                            id={choice.id}
                            index={i}
                            removeChoice={() => {
                              arrayHelpers.remove(i);
                            }}
                          />
                        ))}
                      </SortableContext>
                    </DndContext>
                    <Box
                      sx={{
                        display: "flex",
                        justifyContent: "center",
                        width: "100%",
                      }}
                    >
                      <Button
                        onClick={() => {
                          arrayHelpers.push({
                            value: "",
                            id:
                              values.choices.length > 0
                                ? values.choices.reduce(
                                    (max, choice) =>
                                      choice.id > max ? choice.id : max,
                                    values.choices[0].id,
                                  ) + 1
                                : 1,
                          });
                        }}
                        color="primary"
                      >
                        <Box sx={{ pr: 2 }}>Add Choice</Box> <AddCircleIcon />
                      </Button>
                    </Box>
                  </>
                )}
              </FieldArray>
            )}

          {values.has_value && values.type == "number" && (
            <>
              <Grid size={6}>
                <Field
                  component={TextField}
                  type="number"
                  label="Lower Limit"
                  name="lower_limit"
                  fullWidth
                />
              </Grid>
              <Grid size={6}>
                <Field
                  component={TextField}
                  type="number"
                  label="Upper Limit"
                  name="upper_limit"
                  fullWidth
                />
              </Grid>
            </>
          )}

          {values.hanich_responses && (
            <Grid size={12}>
              <ClassSelect
                objects={groups}
                value={groups.filter((group) => values.groups?.includes(group.id))}
                setValue={(value) =>
                  setFieldValue(
                    "groups",
                    value.map((group) => group.id),
                  )
                }
                name="Student Groups"
                label="Student Groups"
                multiple
              />
            </Grid>
          )}
        </ObjectForm>
      )}
    </Formik>
  );
};
