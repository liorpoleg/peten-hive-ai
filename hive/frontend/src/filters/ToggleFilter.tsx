import FormControlLabel from "@mui/material/FormControlLabel";
import Switch from "@mui/material/Switch";

export const ToggleFilter = ({
  setValue,
  value,
  title,
}: {
  setValue: (value: boolean) => void;
  value: boolean;
  title: string;
}) => (
  <FormControlLabel
    control={
      <Switch
        checked={value}
        onChange={() => {
          setValue(!value);
        }}
      />
    }
    label={title}
    sx={{ height: "100%" }}
  />
);
