import AttachFileIcon from "@mui/icons-material/AttachFile";
import ClearIcon from "@mui/icons-material/Clear";
import FileUploadIcon from "@mui/icons-material/FileUpload";
import Button from "@mui/material/Button";
import IconButton from "@mui/material/IconButton";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { ReactNode, useRef, useState } from "react";

import { ErrorPrompt } from "./MessagePrompt";

const parseConfInt = (number?: number | string | false) => {
  if (typeof number == "number") return number;
  if (!number) return 0;
  const value = /^\d+$/.exec(number);
  if (!value) return 0;
  return parseInt(value[0]);
};

export const FileUploadButton = ({
  filename,
  setFilename,
  setFile,
  label = "Attach File",
  preview,
  limit,
  allowed,
}: {
  filename: string;
  setFilename: (filename: string) => void;
  setFile: (file?: Blob | null) => void;
  preview?: ReactNode;
  label?: string;
  limit?: number;
  allowed?: string[];
}) => {
  const [errorMessage, setErrorMessage] = useState("");
  const inputField = useRef<HTMLInputElement>(null);

  return (
    <>
      <Button
        variant="outlined"
        component="label"
        color="inherit"
        sx={{
          width: "100%",
          height: "100%",
          lineHeight: "inherit",
          color: "rgba(255, 255, 255, 0.23)",
          textTransform: "none",
          "& .MuiIconButton-root": { display: "none" },
          "&:hover": {
            color: "white",
            "& .MuiIconButton-root": { display: "inherit" },
          },
        }}
        startIcon={
          filename ? (
            <AttachFileIcon sx={{ color: "rgba(255, 255, 255, 0.7)" }} />
          ) : (
            <FileUploadIcon sx={{ color: "rgba(255, 255, 255, 0.7)" }} />
          )
        }
        onClick={(e) => {
          if (e.type == "keydown") {
            inputField.current?.click();
          }
        }}
      >
        <Typography
          sx={{ pr: 1, color: "rgba(255, 255, 255, 0.7)" }}
          component="span"
          noWrap
        >
          {preview ?? (filename ? `Attached: ${filename}` : label)}
        </Typography>
        <input
          hidden
          ref={inputField}
          id="file_input"
          name="file_input"
          type="file"
          onChange={(event) => {
            if (event.currentTarget.files?.[0]) {
              const file = event.currentTarget.files[0];
              const reader = new FileReader();
              const maxSize =
                limit ?? parseConfInt(import.meta.env.HIVE_MAX_UPLOAD_SIZE) * 250000; // We multiply by 1000 * 1000 / 4 to get base64 MB
              if (file.size > maxSize) {
                setErrorMessage("File too large!");
              } else if (
                allowed &&
                !allowed.includes(file.name.split(".").pop() ?? "")
              ) {
                setErrorMessage(`Allowed extensions: ${JSON.stringify(allowed)}`);
              } else {
                setFilename(file.name);
                reader.onload = (item) => {
                  if (item.target) setFile(item.target.result as unknown as Blob);
                };
                reader.readAsDataURL(file);
              }
            } else {
              setFile(null);
              setFilename("");
            }
            event.target.value = null as unknown as string;
          }}
        />
        {filename && (
          <Tooltip title="Remove">
            <IconButton
              component="label"
              sx={{
                color: "white",
                position: "absolute",
                right: 10,
              }}
              onClick={(e) => {
                e.preventDefault();
                setFile(null);
                setFilename("");
              }}
              color="inherit"
            >
              <ClearIcon />
            </IconButton>
          </Tooltip>
        )}
      </Button>
      <ErrorPrompt
        message={errorMessage}
        onClose={() => {
          setErrorMessage("");
        }}
      />
    </>
  );
};
