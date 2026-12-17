import { type JSX } from "react";

/** The contract that all Drizzle form UI components must satisfy. */
export type DrizzleFormType<TFormValues> = (props: {
  initialValues: TFormValues;
  onSubmit: (values: TFormValues) => void;
  onCancel?: () => void;
  isLoading: boolean;
  saveButtonLabel: string;
  onDestroy?: () => void;
  isDestroying?: boolean;
  isCreating?: boolean;
  formCacheName: string;
  cacheOverrides?: Record<string, unknown>;
}) => JSX.Element;

/** Props for entity edit wrapper components (mirrors ObjectEditParams). */
export interface DrizzleEditParams {
  onCancel?: () => void;
  onUpdate?: () => void;
  onDestroy?: () => void;
}

/** Props for entity create wrapper components (mirrors ObjectCreateParams). */
export interface DrizzleCreateParams {
  onCancel?: () => void;
  onCreate?: (id: string) => void;
}
