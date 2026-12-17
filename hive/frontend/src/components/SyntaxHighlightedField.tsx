import Box from "@mui/material/Box";
import { TextFieldProps } from "@mui/material/TextField";
import { Field, FastField, FieldAttributes } from "formik";
import vscDarkPlus from "react-syntax-highlighter/dist/cjs/styles/prism/vsc-dark-plus";
import Prism from "react-syntax-highlighter/dist/esm/prism";

export const SyntaxHighlightedField = ({
  language,
  fast = false,
  value,
  ...props
}: FieldAttributes<TextFieldProps> & {
  language: string;
  fast?: boolean;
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
        {...props}
      />
    </Box>
  );
};
