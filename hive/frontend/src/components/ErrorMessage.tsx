import Box from "@mui/material/Box";
import Stack from "@mui/material/Stack";
import Typography from "@mui/material/Typography";

import { parseErrorCode, parseErrorMessage } from "src/utils/parseErrorMessage";

export const ErrorMessage = ({ error }: { error: any }) => (
  <Stack direction="column" justifyContent="center" alignItems="center" spacing={1}>
    <Box sx={{ maxHeight: "420px" }}>
      <img src="/errorcat.png" width={450} height={450} alt="Error Cat" />

      <Typography
        variant="h3"
        sx={{
          zAlign: 999,
          fontWeight: 900,
          transform: "rotate(-4deg) translate(200px, -170px)",
          color: "#fff",
          position: "absolute",
        }}
      >
        {parseErrorCode(error)}
      </Typography>
    </Box>
    <Typography variant="h4">Oh no! We&apos;ve encountered an error 😞</Typography>
    <Typography variant="h5">{parseErrorMessage(error)}</Typography>
  </Stack>
);

export const UIErrorMessage = ({ error }: { error: any }) => (
  <Stack direction="column" justifyContent="center" alignItems="center" spacing={1}>
    <Typography variant="h5" sx={{ m: 0, p: 0, lineHeight: 1, fontWeight: "bold" }}>
      {parseErrorCode(error)}
    </Typography>
    <Typography variant="h6" sx={{ m: 0, p: 0, lineHeight: 1 }}>
      {parseErrorMessage(error)}
    </Typography>
  </Stack>
);
