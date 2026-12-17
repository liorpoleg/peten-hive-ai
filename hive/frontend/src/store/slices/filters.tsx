import { createSlice, PayloadAction } from "@reduxjs/toolkit";

import {
  AssignmentStatusEnum,
  Class,
  CourseUser,
  Program,
} from "src/backend/api/core.schemas";

interface FiltersState {
  objectPrograms: Program[];
  userPrograms: Program[];
  userClasses: Class[];
  userMentor: CourseUser | null;
  objectProgramIds: number[];
  userProgramIds: number[];
  userClassIds: number[];
  userMentorId: number | null;
  assignmentStatuses: AssignmentStatusEnum[];
}

const initialState: FiltersState = {
  objectPrograms: [],
  userPrograms: [],
  userClasses: [],
  userMentor: null,
  objectProgramIds: [],
  userProgramIds: [],
  userClassIds: [],
  userMentorId: null,
  assignmentStatuses: Object.values(AssignmentStatusEnum),
};

const objectsSlice = createSlice({
  name: "filters",
  initialState,
  reducers: {
    setObjectPrograms: (state: FiltersState, action: PayloadAction<Program[]>) => {
      state.objectPrograms = action.payload;
      state.objectProgramIds = action.payload.map((p) => p.id);
    },
    setUserPrograms: (state: FiltersState, action: PayloadAction<Program[]>) => {
      state.userPrograms = action.payload;
      state.userProgramIds = action.payload.map((p) => p.id);
    },
    setUserClasses: (state: FiltersState, action: PayloadAction<Class[]>) => {
      state.userClasses = action.payload;
      state.userClassIds = action.payload.map((c) => c.id);
    },
    setUserMentor: (
      state: FiltersState,
      action: PayloadAction<CourseUser | null>,
    ) => {
      state.userMentor = action.payload;
      state.userMentorId = action.payload ? action.payload.id : null;
    },
    setAssignmentStatuses: (
      state: FiltersState,
      action: PayloadAction<AssignmentStatusEnum[]>,
    ) => {
      state.assignmentStatuses = action.payload;
    },
    clearFilters: () => initialState,
  },
});

export const {
  setObjectPrograms,
  setUserPrograms,
  setUserClasses,
  setUserMentor,
  clearFilters,
  setAssignmentStatuses,
} = objectsSlice.actions;
// eslint-disable-next-line import/no-default-export
export default objectsSlice.reducer;
