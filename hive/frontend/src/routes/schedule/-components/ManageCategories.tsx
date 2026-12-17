import CategoryIcon from "@mui/icons-material/Category";
import EditIcon from "@mui/icons-material/Edit";
import Box from "@mui/material/Box";
import IconButton from "@mui/material/IconButton";
import Stack from "@mui/material/Stack";
import Tooltip from "@mui/material/Tooltip";
import Typography from "@mui/material/Typography";
import { asc } from "drizzle-orm";
import { useState } from "react";

import { ObjectButton } from "src/backend/components/ObjectButton";
import { Boundary } from "src/components/Boundary";
import { ClosableDialog } from "src/components/ClosableDialog";
import {
  CategoryCreate,
  type CategoryData,
  CategoryEdit,
} from "src/powersync/forms/Category";
import { useDrizzle, useDrizzleQuery } from "src/powersync/hooks";
import { schedule_eventcategory } from "src/powersync/schema";

export const ManageCategories = () => {
  const db = useDrizzle();
  const [isOpen, setIsOpen] = useState(false);
  const [editCategory, setEditCategory] = useState<CategoryData | null>(null);

  const { data: categories = [] } = useDrizzleQuery(
    db
      .select({
        id: schedule_eventcategory.id,
        name: schedule_eventcategory.name,
        color: schedule_eventcategory.color,
        has_lesson: schedule_eventcategory.has_lesson,
        visible_to_students: schedule_eventcategory.visible_to_students,
        students_see_subject: schedule_eventcategory.students_see_subject,
        hide_details_in_review: schedule_eventcategory.hide_details_in_review,
      })
      .from(schedule_eventcategory)
      .orderBy(asc(schedule_eventcategory.name)),
    { streams: [{ name: "staff_schedule", waitForStream: true }] },
  );

  const closeEdit = () => {
    setEditCategory(null);
  };

  return (
    <>
      <Tooltip title="Manage Categories">
        <IconButton
          onClick={() => {
            setIsOpen(true);
          }}
          color="primary"
        >
          <CategoryIcon />
        </IconButton>
      </Tooltip>

      <ClosableDialog
        name="Manage Categories"
        open={isOpen}
        onClose={() => {
          setIsOpen(false);
        }}
      >
        <Stack spacing={1}>
          {categories.length === 0 && (
            <Typography color="text.secondary">No categories yet.</Typography>
          )}
          {categories.map((category) => (
            <Stack key={category.id} direction="row" spacing={1} alignItems="center">
              <Box
                sx={{
                  width: 12,
                  height: 12,
                  borderRadius: "50%",
                  backgroundColor: category.color,
                  flexShrink: 0,
                }}
              />
              <Typography flex={1}>{category.name}</Typography>
              <Tooltip title="Edit category">
                <IconButton
                  color="primary"
                  size="small"
                  onClick={() => {
                    setEditCategory(category);
                  }}
                >
                  <EditIcon />
                </IconButton>
              </Tooltip>
            </Stack>
          ))}
          <ObjectButton
            edit={false}
            icon={false}
            name="Category"
            customTitle="Add Category"
          >
            {(close) => <CategoryCreate onCreate={close} onCancel={close} />}
          </ObjectButton>
        </Stack>
      </ClosableDialog>

      <ClosableDialog
        name="Edit Category"
        open={editCategory !== null}
        onClose={closeEdit}
      >
        <Boundary skeleton>
          {editCategory && (
            <CategoryEdit
              id={editCategory.id}
              data={editCategory}
              onUpdate={closeEdit}
              onDestroy={closeEdit}
              onCancel={closeEdit}
            />
          )}
        </Boundary>
      </ClosableDialog>
    </>
  );
};
