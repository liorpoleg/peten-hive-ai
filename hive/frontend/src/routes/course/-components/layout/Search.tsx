import SearchIcon from "@mui/icons-material/Search";
import InputAdornment from "@mui/material/InputAdornment";
import InputBase from "@mui/material/InputBase";
import { alpha, useTheme } from "@mui/material/styles";
import { useRef } from "react";

export const Search = ({
  value,
  onChange,
  placeholder,
}: {
  value: string;
  onChange: (value: string) => void;
  placeholder?: string;
}) => {
  const theme = useTheme();
  const inputRef = useRef<HTMLInputElement>(null);

  return (
    <InputBase
      inputRef={inputRef}
      value={value}
      onChange={(e) => {
        onChange(e.target.value);
      }}
      placeholder={placeholder}
      startAdornment={
        <InputAdornment
          position="start"
          onClick={() => inputRef.current?.focus()}
          sx={{ cursor: "pointer" }}
        >
          <SearchIcon />
        </InputAdornment>
      }
      sx={{
        pl: 1,
        backgroundColor: alpha(theme.palette.common.white, 0.05),
        "&:hover": {
          backgroundColor: alpha(theme.palette.common.white, 0.15),
        },
        height: "100%",
        "& .MuiInputBase-input": {
          pr: 1,
        },
        flexGrow: 0,
        minWidth: "15em",
      }}
      inputProps={{ dir: "auto", width: "100%" }}
    />
  );
};
