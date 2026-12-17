import ButtonBase from "@mui/material/ButtonBase";
import Chip from "@mui/material/Chip";
import Stack from "@mui/material/Stack";

import { Link } from "src/components/Links";
import { useImmutableUserData } from "src/routes/login/-components/hooks";

export const ClassLink = ({
  attendees,
}: {
  attendees: readonly { name: string; id: number; description?: string }[];
}) => {
  const { isSegel } = useImmutableUserData();
  return (
    <Stack direction="row" flexWrap="wrap">
      {attendees.map((attendee) =>
        isSegel ? (
          <Link key={attendee.id} to="/mentor/classes" search={{ id: attendee.id }}>
            <Chip
              component={ButtonBase}
              label={`${attendee.name}${attendee.description ? ` - ${attendee.description}` : ""}`}
              size="small"
              sx={{
                m: 0.5,
              }}
            />
          </Link>
        ) : (
          <Chip
            key={attendee.id}
            label={attendee.name}
            size="small"
            sx={{
              m: 0.5,
            }}
          />
        ),
      )}
    </Stack>
  );
};
