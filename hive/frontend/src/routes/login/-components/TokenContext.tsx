import { createContext } from "react";

import { Clearance } from "src/backend/api/core.enums";
import { CourseTokenObtainPair } from "src/backend/api/core.schemas";

export const TokenContext = createContext<
  | {
      token: CourseTokenObtainPair | undefined;
      clearance: Clearance;
      setToken: (token: CourseTokenObtainPair | undefined) => void;
      expires: number;
    }
  | undefined
>(undefined);
