import { useQueryClient } from "@tanstack/react-query";
import { useNavigate, useRouter, useRouterState } from "@tanstack/react-router";
import { useCallback, useContext, useEffect, useMemo } from "react";
import { useDispatch } from "react-redux";

import {
  useManagementUsersMeRetrieveSuspense,
  useTokenRefreshCreate,
} from "src/backend/api/core";
import { Clearance } from "src/backend/api/core.enums";
import { Me } from "src/backend/api/core.schemas";
import { messageWorker } from "src/layout/notifications/messageWorker";
import { clearPowerSync } from "src/powersync/db";
import { clearFilters } from "src/store/slices/filters";

import { TokenContext } from "./TokenContext";

/**
 * This is a generic hook allowing to get all or only part of a user's data.\
 * For immutable data (data that shouldn't change, only when the user changes - logs out / in) use {@link useImmutableUserData}.\
 * For selecting specific fields, use the `selectKeys` param.
 *
 * @param selectKeys if passed, filter the data based on those keys and only rerender if their value is changed.
 */
export function useAllUserData(): Me;
export function useAllUserData<Keys extends (keyof Me)[]>(
  ...selectKeys: Keys
): Pick<Me, Keys[number]>;
export function useAllUserData<Keys extends (keyof Me)[]>(
  ...selectKeys: Keys
): Pick<Me, Keys[number]> {
  const { data: user } = useManagementUsersMeRetrieveSuspense({
    query: {
      refetchInterval: 10000,
      refetchIntervalInBackground: true,
      select: (data) =>
        selectKeys.length === 0
          ? data
          : (Object.fromEntries(selectKeys.map((key) => [key, data[key]])) as Pick<
              Me,
              Keys[number]
            >),
    },
  });

  return user;
}

/**
 * A hook for the user's immutable data - data that shouldn't change in the user, only between users (logoffs, logins).
 * For other fields, use {@link useAllUserData}.
 */
export const useImmutableUserData = () => {
  const user = useAllUserData(
    "clearance",
    "id",
    "username",
    "display_name",
    "teacher",
  );

  return useMemo(
    () => ({
      isHanich: user.clearance < Clearance.Checker,
      isChecker: user.clearance >= Clearance.Checker,
      isSegel: user.clearance >= Clearance.Segel,
      isAdmin: user.clearance >= Clearance.Admin,
      ...user,
    }),
    [user],
  );
};

export const useAuth = () => {
  const context = useContext(TokenContext);
  if (!context) {
    throw new Error("useAuth must be used within a TokenProvider");
  }

  const queryClient = useQueryClient();
  const dispatch = useDispatch();

  const logout = useCallback(() => {
    clearPowerSync();
    context.setToken(undefined);
    queryClient.clear();
    localStorage.clear();
    dispatch(clearFilters());
    if (navigator.serviceWorker.controller) {
      messageWorker({ type: "clear" });
    }
  }, [context, dispatch, queryClient]);

  return {
    token: context.token,
    setToken: context.setToken,
    logout,
    expires: context.expires,
  };
};

export const useAuthManagement = () => {
  const { token, expires } = useAuth();

  const refresh = useForceRefreshToken();

  const navigate = useNavigate();
  const isLogin = useRouterState({
    select: (state) => state.location.pathname.startsWith("/login"),
  });
  // Don't use useRouterState() for state.location.href to avoid unnecessary re-renders
  const router = useRouter();

  useEffect(() => {
    if (!token && !isLogin) {
      navigate({
        to: "/login",
        search: {
          returnUrl: router.state.location.href,
          registered: undefined,
        },
      });
    }
  }, [navigate, isLogin, router, token]);

  useEffect(() => {
    const interval = setInterval(() => {
      if (!token) return;

      const now = Date.now() / 1000;

      if (now >= expires - 600) {
        refresh();
      }
    }, 10000);
    return () => {
      clearInterval(interval);
    };
  }, [expires, refresh, token]);
};

const useForceRefreshToken = () => {
  const { token, setToken, logout } = useAuth();

  const refreshMutation = useTokenRefreshCreate();

  return () => {
    if (!token) return false;

    refreshMutation.mutate(
      { data: { refresh: token.refresh } },
      {
        onError: (e) => {
          console.error(e);
          logout();
          return false;
        },
        onSuccess: (token) => {
          setToken(token);
          return true;
        },
      },
    );
  };
};
