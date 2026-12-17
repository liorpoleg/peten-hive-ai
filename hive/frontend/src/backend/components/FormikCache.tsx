import { parseISO } from "date-fns";
import { useFormikContext } from "formik";
import { useEffect, useRef } from "react";
import isEqual from "react-fast-compare";
import { useDebouncedCallback } from "use-debounce";

export const FormikCache = ({
  name,
  cacheOverrides,
}: {
  name: string;
  cacheOverrides?: Record<string, unknown>;
}) => {
  const { values, setValues } = useFormikContext();
  const prefValuesRef = useRef<any>(null);

  const onSave = (values: any) => {
    if (
      (name.endsWith("assignment_response") &&
        Object.prototype.hasOwnProperty.call(values, "file")) ||
      (name.endsWith("help_response") &&
        Object.prototype.hasOwnProperty.call(values, "file"))
    ) {
      window.localStorage.setItem(
        name,
        JSON.stringify({
          ...values,
          file: undefined,
          file_name: undefined,
          file_input: undefined,
        }),
      );
    } else {
      window.localStorage.setItem(name, JSON.stringify(values));
    }
  };

  const debouncedOnSave = useDebouncedCallback(onSave, 300);

  useEffect(() => {
    const savedForm = window.localStorage.getItem(name);

    if (savedForm) {
      // eslint-disable-next-line @typescript-eslint/no-unsafe-assignment
      const parsedForm = JSON.parse(savedForm, (key, value) => {
        if (key.endsWith("date")) {
          // eslint-disable-next-line @typescript-eslint/no-unsafe-argument
          return parseISO<Date, Date>(value);
        }
        // eslint-disable-next-line @typescript-eslint/no-unsafe-return
        return value;
      });

      // eslint-disable-next-line @typescript-eslint/no-unsafe-assignment
      const restored = cacheOverrides
        ? { ...parsedForm, ...cacheOverrides }
        : parsedForm;
      // eslint-disable-next-line @typescript-eslint/no-unsafe-assignment
      prefValuesRef.current = restored;
      setValues(restored);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps -- cacheOverrides intentionally excluded; only applied on mount
  }, [name, setValues]);

  useEffect(() => {
    if (!isEqual(prefValuesRef.current, values)) {
      debouncedOnSave(values);
    }
  });

  useEffect(() => {
    prefValuesRef.current = values;
  });

  return null;
};
