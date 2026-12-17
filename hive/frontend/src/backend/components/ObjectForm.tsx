import DeleteForeverIcon from "@mui/icons-material/DeleteForever";
import Box from "@mui/material/Box";
import Button from "@mui/material/Button";
import Grid from "@mui/material/Grid";
import { Form } from "formik";
import { ReactNode, useState } from "react";

import { DestroyDialog } from "./DestroyDialog";
import { FormikCache } from "./FormikCache";

export type ObjectFormType<TCreateRequest, TRequest, TExtra = undefined> = (props: {
  initialValues: TCreateRequest;
  onSubmit: (object: TRequest) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  isCreating?: boolean;
  extra: TExtra;
  formCacheName: string;
  cacheOverrides?: Record<string, unknown>;
}) => JSX.Element;

export const ObjectForm = ({
  name,
  submitForm,
  onCancel,
  isLoading,
  saveButtonLabel,
  onDestroy,
  isDestroying,
  children,
  enabled,
  customButtons,
  noSubmit = false,
  formCacheName,
  cacheOverrides,
  spacing = 2,
}: {
  name: string;
  submitForm: () => Promise<void>;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: ReactNode;
  onDestroy?: () => void;
  isDestroying?: boolean;
  children: ReactNode;
  enabled: boolean;
  customButtons?: ReactNode;
  noSubmit?: boolean;
  formCacheName: string;
  cacheOverrides?: Record<string, unknown>;
  spacing?: number;
}) => {
  const [destroyDialog, setDestroyDialog] = useState(false);
  return (
    <>
      <Form noValidate style={{ width: "100%" }}>
        {formCacheName != "" && (
          <FormikCache name={formCacheName} cacheOverrides={cacheOverrides} />
        )}
        <Grid container spacing={spacing}>
          {children}
        </Grid>
        <Box sx={{ m: spacing }} />
        <Grid container spacing={1}>
          {!noSubmit && (
            <Grid size="grow">
              <Button
                loading={isLoading}
                variant="contained"
                onClick={submitForm}
                disabled={!enabled}
                sx={{ width: "100%" }}
              >
                {saveButtonLabel}
              </Button>
            </Grid>
          )}
          {customButtons}

          {onCancel && (
            <Grid size="grow">
              <Button variant="outlined" onClick={onCancel} sx={{ width: "100%" }}>
                Cancel
              </Button>
            </Grid>
          )}
          {onDestroy && (
            <Grid size="grow">
              <Button
                sx={{ width: "100%" }}
                variant="outlined"
                onClick={() => {
                  setDestroyDialog(true);
                }}
                color="error"
              >
                <DeleteForeverIcon />
              </Button>
            </Grid>
          )}
        </Grid>
      </Form>
      {onDestroy && (
        <DestroyDialog
          name={name}
          onClose={() => {
            setDestroyDialog(false);
          }}
          onDestroy={onDestroy}
          open={destroyDialog}
          isDestroying={isDestroying}
        />
      )}
    </>
  );
};
