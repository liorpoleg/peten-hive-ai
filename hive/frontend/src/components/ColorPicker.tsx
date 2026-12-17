import { TextFieldProps } from "@mui/material/TextField";
import { Field, FieldAttributes } from "formik";
import { TextField } from "formik-mui";

export const ColorPicker = ({
  colorChoice,
  ...props
}: {
  colorChoice: string;
} & FieldAttributes<TextFieldProps>) => (
  <Field
    component={TextField}
    sx={{
      width: "100%",
      ":before": {
        position: "absolute",
        top: 0,
        left: 0,
        lineHeight: 3.5,
        pl: 2,
        content: `"${colorChoice}"`,
        color: colorChoice,
        filter: "invert(100%)",
        pointerEvents: "none",
        zIndex: 100,
      },
      "& .MuiInputBase-root": {
        backgroundColor: colorChoice,
      },
      input: { opacity: 0 },
    }}
    type="color"
    {...props}
  />
);
