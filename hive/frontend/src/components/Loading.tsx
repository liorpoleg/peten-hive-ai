import Box from "@mui/material/Box";
import CircularProgress from "@mui/material/CircularProgress";
import Fade from "@mui/material/Fade";
import LinearProgress from "@mui/material/LinearProgress";
import Skeleton from "@mui/material/Skeleton";
import { useTheme } from "@mui/material/styles";

export const Loader = ({
  loading,
  spinner = false,
  skeleton = false,
  full,
}: {
  loading: boolean;
  spinner?: boolean;
  skeleton?: boolean;
  full?: boolean;
}) => {
  const theme = useTheme();
  return (
    <>
      <div />
      {spinner ? (
        <Box
          sx={{
            position: "absolute",
            padding: 0,
            top: "calc(50% - 20px)",
            margin: 0,
            left: "calc(50% - 20px)",
          }}
        >
          <Fade in={loading} timeout={1000}>
            <CircularProgress color="primary" />
          </Fade>
        </Box>
      ) : skeleton ? (
        <>
          <Box sx={{ height: full ? "100%" : "20vh" }} />
          <Box
            sx={{
              position: "absolute",
              padding: 0,
              top: 0,
              margin: 0,
              left: 0,
              height: "100%",
              width: "100%",
            }}
          >
            <Skeleton variant="rectangular" height="100%" />
          </Box>
        </>
      ) : (
        <Box
          sx={{
            position: "fixed",
            padding: 0,
            top: 0,
            margin: 0,
            left: 0,
            maxWidth: "100vw",
            width: "100vw",
            zIndex: theme.zIndex.appBar + 1,
          }}
        >
          <Fade in={loading} timeout={1000}>
            <LinearProgress color="primary" />
          </Fade>
        </Box>
      )}
    </>
  );
};
