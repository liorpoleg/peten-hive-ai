import Autocomplete from "@mui/material/Autocomplete";
import Box from "@mui/material/Box";
import Chip from "@mui/material/Chip";
import List from "@mui/material/List";
import TextField from "@mui/material/TextField";
import { useVirtualizer } from "@tanstack/react-virtual";
import { FormikErrors, FormikTouched } from "formik";
import { matchSorter } from "match-sorter";
import {
  Children,
  forwardRef,
  HTMLAttributes,
  ReactElement,
  ReactNode,
  useEffect,
  useRef,
} from "react";

export type ObjectSelectValue<Value, Multiple> = Multiple extends true
  ? Value[]
  : Value | null;

export type ObjectSelectProps<T, Multiple extends boolean | undefined> = {
  objects: T[];
  value: ObjectSelectValue<T, Multiple>;
  setValue: (value: ObjectSelectValue<T, Multiple>) => void;
  objectToString: (object: T) => string;
  name: string;
  touched?: boolean | FormikTouched<T | undefined> | FormikTouched<T | undefined>[];
  errors?:
    | string
    | string[]
    | FormikErrors<T | undefined>
    | FormikErrors<T | undefined>[];
  label: string;
  required?: boolean;
  customRender?: (option: T) => ReactNode;
  iconRender?: (option: T) => ReactElement;
  multiple?: Multiple;
  hideTagName?: boolean;
  disabled?: boolean;
} & (T extends { id: number | string }
  ? {
      getId?: (object: T) => string | number | null;
    }
  : { getId: (object: T) => string | number | null });

const ListboxComponent = forwardRef<HTMLDivElement, HTMLAttributes<HTMLElement>>(
  (props, ref) => {
    const { children, ...other } = props;
    const items = Children.toArray(children) as ReactElement[];
    const itemCount = items.length;

    const scrollRef = useRef<HTMLDivElement>(null);

    const virtualizer = useVirtualizer({
      count: itemCount,
      getScrollElement: () => scrollRef.current,
      estimateSize: () => 35,
    });

    return (
      // Autocomplete needs the ref to be on the outermost element
      <div ref={ref}>
        <List {...other} ref={scrollRef} component="div" sx={{ overflow: "auto" }}>
          <div
            style={{
              position: "relative",
              height: `${virtualizer.getTotalSize()}px`,
              width: "100%",
            }}
          >
            {virtualizer.getVirtualItems().map((item) => (
              <div
                key={item.key}
                data-index={item.index}
                ref={virtualizer.measureElement}
                style={{
                  position: "absolute",
                  width: "100%",
                  transform: `translateY(${item.start}px)`,
                }}
              >
                {items[item.index]}
              </div>
            ))}
          </div>
        </List>
      </div>
    );
  },
);
ListboxComponent.displayName = "ListboxComponent";

const getIdDefault = <T extends { id: number | string }>(object: T) => object.id;

export const ObjectSelect = <T, Multiple extends boolean | undefined = false>({
  objects,
  value,
  setValue,
  objectToString,
  name,
  touched = false,
  errors = undefined,
  label,
  required = false,
  customRender,
  iconRender,
  multiple,
  hideTagName = false,
  disabled = false,
  getId = getIdDefault,
}: ObjectSelectProps<T, Multiple>) => {
  const inputRef = useRef<HTMLInputElement>(null);
  // Remove value if it no longer exists
  useEffect(() => {
    if (multiple) {
      // @ts-expect-error TS does not understand that multiple implies the type of value
      // eslint-disable-next-line @typescript-eslint/no-unsafe-assignment, @typescript-eslint/no-unsafe-call
      const goodValues = value.filter(
        // @ts-expect-error TS does not understand that multiple implies the type of value
        // eslint-disable-next-line @typescript-eslint/no-unsafe-argument
        (v) => objects.findIndex((o) => getId(o) == getId(v)) != -1,
      );
      // @ts-expect-error TS does not understand that multiple implies the type of value
      // eslint-disable-next-line @typescript-eslint/no-unsafe-member-access
      if (goodValues.length != value.length) {
        // eslint-disable-next-line @typescript-eslint/no-unsafe-argument
        setValue(goodValues);
      }
    } else {
      // @ts-expect-error TS does not understand that multiple implies the type of value
      // eslint-disable-next-line @typescript-eslint/no-unnecessary-condition
      if (value && objects.findIndex((o) => getId(o) == getId(value)) == -1) {
        // @ts-expect-error TS does not understand that multiple implies the type of setValue
        setValue(null);
      }
    }
  }, [getId, multiple, objects, setValue, value]);

  return (
    <Autocomplete
      slotProps={{ listbox: { component: ListboxComponent } }}
      options={objects}
      isOptionEqualToValue={(option: T, value: T) => getId(option) == getId(value)}
      getOptionLabel={(option: T) => objectToString(option)}
      value={value}
      multiple={multiple}
      onChange={(_, option) => {
        setValue(option);
        if (inputRef.current) inputRef.current.focus();
      }}
      style={{ width: "100%" }}
      filterOptions={(options, { inputValue }) =>
        inputValue === ""
          ? options
          : matchSorter(options, inputValue, {
              keys: [(item) => objectToString(item)],
            })
      }
      // @ts-expect-error TS does not understand that multiple implies the type of value
      renderValue={
        multiple
          ? (value: T[], getTagProps) => (
              <>
                {value.map((option: T, index: number) => {
                  // @ts-expect-error TS does not understand that multiple implies the type of value
                  const { key: keyProp, ...props } = getTagProps({ index });
                  const key = keyProp as string;
                  return (
                    <Chip
                      key={key}
                      variant="outlined"
                      label={hideTagName ? undefined : objectToString(option)}
                      icon={iconRender ? iconRender(option) : undefined}
                      {...props}
                    />
                  );
                })}
              </>
            )
          : undefined
      }
      renderOption={(props: any, option: T) => (
        <Box component="li" {...props} key={getId(option)}>
          {customRender ? customRender(option) : objectToString(option)}
        </Box>
      )}
      disabled={disabled}
      disableClearable={required}
      renderInput={(params) => (
        <TextField
          {...params}
          name={name}
          error={touched && !!errors}
          // eslint-disable-next-line @typescript-eslint/no-base-to-string
          helperText={errors?.toString()}
          label={label}
          required={required}
          slotProps={{ formHelperText: { error: true } }}
          inputRef={inputRef}
          variant="outlined"
        />
      )}
    />
  );
};
