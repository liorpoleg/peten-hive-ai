import Stack, { StackProps } from "@mui/material/Stack";

export const TitleStack = (props: StackProps) => (
  <Stack
    justifyContent="start"
    alignItems="center"
    direction="row"
    sx={{ "& .MuiTypography-h4": { marginBottom: 0 }, width: "100%" }}
    {...props}
    spacing={1}
  />
);
