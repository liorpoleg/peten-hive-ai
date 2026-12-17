import { jwtDecode } from "jwt-decode";
import { ReactNode, useEffect, useMemo } from "react";
import { z } from "zod";

import { Clearance } from "src/backend/api/core.enums";
import { CourseTokenObtainPair } from "src/backend/api/core.schemas";

import { TokenContext } from "./TokenContext";
import { useLocalStorage } from "./useLocalStorage";

const tokenSchema = z.object({
  access: z.string(),
  refresh: z.string(),
});

interface JWTAuth {
  jwtAuth: {
    name: "jwtAuth";
    schema: {
      type: "http";
      scheme: "bearer";
      bearerFormat: "JWT";
    };
    value: string;
  };
}

export const TokenProvider = ({ children }: { children: ReactNode }) => {
  const [, setApiToken] = useLocalStorage<JWTAuth | undefined>(
    "authorized",
    undefined,
  );

  // This is the token used by the frontend
  const [token, setToken] = useLocalStorage<CourseTokenObtainPair | undefined>(
    "token",
    undefined,
  );

  const { expires, clearance } = useMemo(() => {
    if (token) {
      try {
        const parsed = tokenSchema.parse(token);
        const decoded = jwtDecode<{
          token_type: string;
          exp: number;
          iat: number;
          jti: string;
          user_id: number;
          clearance: number;
        }>(parsed.access);
        return { expires: decoded.exp, clearance: decoded.clearance as Clearance };
      } catch (e) {
        console.error(e);
      }
    }
    return { expires: -1, clearance: Clearance.Logged_Out };
  }, [token]);

  useEffect(() => {
    if (token) {
      document.cookie = `token=${token.access}; path=/; Secure`;
      setApiToken({
        jwtAuth: {
          name: "jwtAuth",
          schema: {
            type: "http",
            scheme: "bearer",
            bearerFormat: "JWT",
          },
          value: token.access,
        },
      });
    } else {
      document.cookie = "token=''; path=/; Secure";
      setApiToken(undefined);
    }
  }, [setApiToken, token]);

  const contextValue = useMemo(
    () => ({ token, setToken, clearance, expires }),
    [clearance, expires, setToken, token],
  );

  return <TokenContext value={contextValue}>{children}</TokenContext>;
};
