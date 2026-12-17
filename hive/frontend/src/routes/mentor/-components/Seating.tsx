import {
  DndContext,
  DragEndEvent,
  PointerSensor,
  useSensor,
  useSensors,
} from "@dnd-kit/core";
import { restrictToParentElement } from "@dnd-kit/modifiers";
import ChairIcon from "@mui/icons-material/Chair";
import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import { useTheme } from "@mui/material/styles";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";

import {
  useCourseProgramsListSuspense,
  useManagementClassesAutoSeatCreate,
  useManagementSeatingListSuspense,
  useManagementSeatingPartialUpdate,
} from "src/backend/api/core";
import { Seating as SeatingType } from "src/backend/api/core.schemas";
import { ObjectButton } from "src/backend/components/ObjectButton";
import { SeatingCreate } from "src/backend/forms/Seating";
import { TitleStack } from "src/components/TitleStack";

import { DraggableMentorUser } from "./User";

type SeatCache = Record<
  number,
  {
    id: number;
    hanich: number;
    classroom: number;
    x: number;
    y: number;
  }
>;
const createCache = (seats: SeatingType[]) =>
  Object.assign({}, ...seats.map((seat) => ({ [seat.id]: seat }))) as SeatCache;

export const Seating = ({
  classroom,
  programId,
}: {
  classroom: number;
  programId: number;
}) => {
  /*
  Short explanation of what's going on here:
  1. Seats are a list of dicts, which makes getting things from require find. We transform it into a dict, with the keys as student IDS.
  2. We cache that in state, so that after a student is moved they stay in place, instead of popping back to where they were until we 
     fetch updated data from the server.
  The rest is standard DND/ReactQuery boilerplate.
  */

  const { data: programs } = useCourseProgramsListSuspense();
  const program = programs.find((p) => p.id == programId);

  const sensors = useSensors(
    useSensor(PointerSensor, {
      activationConstraint: {
        distance: 8,
      },
    }),
  );

  const queryClient = useQueryClient();

  const update = () => {
    queryClient.invalidateQueries({
      queryKey: ["api", "core", "management", "seating"],
    });
  };

  const mutation = useManagementSeatingPartialUpdate();

  const { data: seats } = useManagementSeatingListSuspense({
    classroom__id: classroom,
  });
  const [cacheSeats, setCacheSeats] = useState<SeatCache>(createCache(seats));

  useEffect(() => {
    setCacheSeats(createCache(seats));
  }, [seats, setCacheSeats]);

  const handleDrop = ({ delta, active }: DragEndEvent) => {
    const id = parseInt(active.id.toString());

    const oldCoordinates = cacheSeats[id];

    const x = Math.round((oldCoordinates.x + delta.x) / 20) * 20;
    const y = Math.round((oldCoordinates.y + delta.y) / 20) * 20;

    setCacheSeats((cachesSeats) => ({
      ...cachesSeats,
      [id]: { ...oldCoordinates, x, y },
    }));

    mutation.mutate(
      { id: oldCoordinates.id, data: { x, y } },
      { onSuccess: update },
    );
  };

  const theme = useTheme();
  const autoSeatMutation = useManagementClassesAutoSeatCreate();

  return (
    <Box sx={{ display: "flex", flexDirection: "column", height: "100%" }}>
      <TitleStack sx={{ mb: 1 }}>
        <Typography variant="h4">Seating</Typography>
        <ObjectButton edit={false} icon name="Seat">
          {(closeCallback) => (
            <SeatingCreate
              classroom={classroom}
              onCreate={closeCallback}
              onCancel={closeCallback}
            />
          )}
        </ObjectButton>
        {program && program.auto_room && (
          <Tooltip title="Auto-Seat Students According to Hostname">
            <IconButton
              color="primary"
              onClick={() => {
                autoSeatMutation.mutate(
                  { id: classroom },
                  {
                    onSuccess: () => {
                      queryClient.invalidateQueries({
                        queryKey: ["api", "core", "management", "seating"],
                      });
                      queryClient.invalidateQueries({
                        queryKey: ["api", "core", "management", "users"],
                      });
                    },
                  },
                );
              }}
            >
              <ChairIcon />
            </IconButton>
          </Tooltip>
        )}
      </TitleStack>
      <Box
        sx={{ position: "relative", width: "100%", flexGrow: 1, overflowX: "auto" }}
      >
        <div
          style={{
            width: "100%",
            height: "100%",
            minWidth: Math.max(...seats.map((seat) => seat.x)) + 100,
            minHeight: 631,
            backgroundSize: "20px 20px",
            backgroundImage: `radial-gradient(circle, ${theme.palette.grey[700]} 1px, rgba(0, 0, 0, 0) 1px)`,
          }}
        >
          <DndContext
            sensors={sensors}
            modifiers={[restrictToParentElement]}
            onDragEnd={handleDrop}
          >
            {seats.map((seat) => {
              if (!(seat.id in cacheSeats)) return null;
              const cachedSeat = cacheSeats[seat.id];
              return <DraggableMentorUser seat={cachedSeat} key={cachedSeat.id} />;
            })}
          </DndContext>
        </div>
      </Box>
    </Box>
  );
};
