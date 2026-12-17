import Box from "@mui/material/Box";
import Fade from "@mui/material/Fade";
import MenuItem from "@mui/material/MenuItem";
import Paper from "@mui/material/Paper";
import Popper from "@mui/material/Popper";
import { TextFieldProps } from "@mui/material/TextField";
import Typography from "@mui/material/Typography";
import { Field, FastField, FieldAttributes } from "formik";
import { TextFieldProps as FormikTextFieldProps, TextField } from "formik-mui";
import { useRef, useState } from "react";
import vscDarkPlus from "react-syntax-highlighter/dist/cjs/styles/prism/vsc-dark-plus";
import Prism from "react-syntax-highlighter/dist/esm/prism";

const AutoComplete = ({
  onBlur,
  onFocus,
  options,
  currentValue,
  setValue,
  ...props
}: {
  setValue: (option: string) => void;
  options: string[];
  currentValue: string;
} & FormikTextFieldProps) => {
  const [focused, setFocused] = useState(false);
  const ref = useRef<HTMLInputElement>(null);

  const filteredOptions = options.filter(
    (o) =>
      o.toLowerCase().startsWith(currentValue.toLowerCase()) &&
      o.toLowerCase() != currentValue.toLowerCase(),
  );

  return (
    <>
      <TextField
        onBlur={(event) => {
          setFocused(false);
          if (onBlur) onBlur(event);
        }}
        onFocus={(event) => {
          setFocused(true);
          if (onFocus) onFocus(event);
        }}
        inputRef={ref}
        {...props}
      />
      {ref.current && (
        <Popper open={focused} anchorEl={ref.current} transition sx={{ zIndex: 1 }}>
          {({ TransitionProps }) => (
            <Fade {...TransitionProps} timeout={350}>
              <Paper sx={{ mt: 2, width: (ref.current?.clientWidth ?? 0) + 14 }}>
                {filteredOptions.map((option) => (
                  <MenuItem
                    key={option}
                    onClick={() => {
                      setValue(option);
                    }}
                  >
                    <Typography noWrap>{option}</Typography>
                  </MenuItem>
                ))}
              </Paper>
            </Fade>
          )}
        </Popper>
      )}
    </>
  );
};
export const AutocompleteSyntaxHighlightedField = ({
  language,
  fast = false,
  value,
  setValue,
  ...props
}: FieldAttributes<TextFieldProps> & {
  setValue: (option: string) => void;
  language: string;
  fast?: boolean;
  options: readonly string[];
}) => {
  const FieldComponent = fast ? FastField : Field;
  return (
    <Box sx={{ position: "relative" }}>
      <Prism
        language={language}
        style={vscDarkPlus}
        customStyle={{
          border: "none",
          borderRadius: "0",
          background: "none",
          padding: 0,
          margin: 0,
          position: "absolute",
          top: "16.5px",
          left: "14px",
          bottom: 0,
          right: "14px",
          lineHeight: "1.5em",
          pointerEvents: "none",
          overflowWrap: "anywhere",
          overflow: "hidden",
        }}
        dir="auto"
        codeTagProps={{
          style: {
            fontSize: "16px",
            lineHeight: "1.5em",
            fontFamily: "Miriam Libre",
            textAlign: "initial",
          },
          dir: "auto",
        }}
        wrapLongLines
        wrapLines
        lineProps={{ dir: "auto", style: { display: "block" } }}
      >
        {typeof value === "number" ? value.toString() : value}
      </Prism>
      <FieldComponent
        slotProps={{
          input: {
            spellCheck: "false",
            dir: "auto",
            sx: {
              fontFamily: "Miriam Libre",
              lineHeight: "1.5em",
              caretColor: "white",
              color: "transparent",
              overflow: "hidden",
            },
          },
        }}
        // eslint-disable-next-line @typescript-eslint/no-unsafe-assignment
        value={value}
        component={AutoComplete}
        currentValue={value as string}
        setValue={setValue}
        {...props}
      />
    </Box>
  );
};
