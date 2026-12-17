import Grid from "@mui/material/Grid";
import { ReactNode, useEffect, useState } from "react";
import { useSelector } from "react-redux";

import { useHelpListSuspense } from "src/backend/api/core";
import {
  HelpListParams,
  HelpStatusEnum,
  HelpTypeEnum,
} from "src/backend/api/core.schemas";
import { Boundary } from "src/components/Boundary";
import { CardGrid, CardGridItem } from "src/components/CardGrid";
import { useResettingState } from "src/components/useResettingState";
import { UpDownOrder } from "src/filters/Order";
import { useImmutableUserData } from "src/routes/login/-components/hooks";
import { RootState } from "src/store";

import { CloseAllHelps } from "./CloseAllHelps";
import { Help } from "./Help";
import { PaginatedHeader } from "./PaginatedHeader";

const Helps = ({
  params,
  offset,
  amount,
  rows,
  order,
  setAmount,
  setCount,
  name,
}: {
  offset: number;
  rows: number;
  amount: number;
  order: string;
  setAmount: (amount: number) => void;
  setCount: (count: number | undefined) => void;
  params: HelpListParams;
  name: string;
}) => {
  const { id } = useImmutableUserData();
  const { data } = useHelpListSuspense(
    {
      ...params,
      limit: amount,
      offset,
      ordering: order,
    },
    {
      query: {
        refetchInterval: 10000,
      },
    },
  );

  useEffect(() => {
    setCount(data.count);
  }, [data, setCount]);

  return (
    <CardGrid
      notFoundText={`No ${name} found`}
      offset={offset}
      rows={rows}
      setAmount={setAmount}
      amount={data.results.length}
      count={data.count ? data.count : 0}
    >
      <>
        {data.results.map((help) => (
          <CardGridItem
            key={help.id}
            opacity={help.checker && help.checker != id ? 0.25 : 1}
          >
            <Help help={help} />
          </CardGridItem>
        ))}
      </>
    </CardGrid>
  );
};
interface helpListParamsProps {
  status?: HelpStatusEnum[];
  classrooms?: number[] | null;
  user?: number[] | null;
  exercise?: number | null;
  module?: number | null;
  subject?: number | null;
  type?: HelpTypeEnum[];
  current?: boolean;
  mentor?: number[] | null;
  created_by?: number;
  free_text?: string;
}
const useHelpListParams = ({
  status,
  classrooms,
  user,
  exercise,
  module,
  subject,
  type,
  current,
  mentor,
  created_by,
  free_text,
}: helpListParamsProps) => {
  const userProgramIds = useSelector(
    (state: RootState) => state.filters.userProgramIds,
  );

  return {
    user__program__id__in: userProgramIds,
    ...(classrooms ? { user__classes__id__in: classrooms } : {}),
    ...(user ? { user__id__in: user } : {}),
    ...(exercise ? { for_exercise__id: exercise } : {}),
    ...(module ? { for_exercise__parent_module__id: module } : {}),
    ...(subject ? { for_exercise__parent_module__parent_subject__id: subject } : {}),
    ...(status ? { help_status__in: status } : {}),
    ...(type ? { help_type__in: type } : {}),
    ...(current ? { current: true } : {}),
    ...(mentor ? { user__mentor__id__in: mentor } : {}),
    ...(created_by ? { created_by } : {}),
    ...(free_text ? { free_text } : {}),
  };
};

export interface BaseHelpListProps {
  rows?: number;
  initialOrder?: "-last_response" | "last_response";
  titlerank?: "h4" | "h3";
  alwaysExpanded?: boolean;
  expandedByDefault?: boolean;
}

export const BaseHelpList = ({
  name,
  rows = 2,
  initialOrder = "-last_response",
  titlerank = "h4",
  extraButtons = undefined,
  extraFilters = undefined,
  extraParams = undefined,
  alwaysExpanded = false,
  expandedByDefault = false,
}: BaseHelpListProps & {
  name: string;
  extraButtons?: ReactNode;
  extraFilters?: ReactNode;
  extraParams?: helpListParamsProps;
}) => {
  const { isSegel } = useImmutableUserData();
  const [amount, setAmount] = useState(8);

  const [offset, setOffset] = useState(0);

  const [count, setCount] = useState<number | undefined>(undefined);

  const [isFiltering, setIsFiltering] = useState(false);

  const [order, setOrder] = useResettingState<"-last_response" | "last_response">(
    initialOrder,
  );

  const [expanded, setExpanded] = useState(
    expandedByDefault || alwaysExpanded || false,
  );

  const queryParams = useHelpListParams({ ...extraParams });

  const extraParamsString = JSON.stringify(extraParams); // using JSON.stringify to create a stable reference for useEffect
  useEffect(() => {
    setOffset(0);
  }, [extraParamsString, order]);

  if (count !== undefined && amount > 0 && offset >= count) {
    const lastPageOffset = Math.max(0, (Math.ceil(count / amount) - 1) * amount);
    if (lastPageOffset !== offset) {
      setOffset(lastPageOffset);
    }
  }

  return (
    <>
      <PaginatedHeader
        name={name}
        rank={titlerank}
        amount={amount}
        offset={offset}
        count={count}
        setOffset={setOffset}
        expandable={!!extraFilters}
        filtersExpanded={isFiltering}
        setFiltersExpanded={setIsFiltering}
        setExpanded={alwaysExpanded ? undefined : setExpanded}
        expanded={expanded}
        extraButtons={
          <Boundary ui>
            {extraButtons}
            {isSegel && (
              <Grid sx={{ ml: 1 }}>
                <CloseAllHelps params={queryParams} />
              </Grid>
            )}
            <Grid sx={{ ml: 0.5 }}>
              <UpDownOrder
                setOrder={setOrder}
                order={order}
                upValue={"last_response" as const}
                downValue={"-last_response" as const}
                title={
                  order == "last_response"
                    ? "Sort newest to oldest"
                    : "Sort oldest to newest"
                }
              />
            </Grid>
          </Boundary>
        }
      >
        <Boundary ui>{extraFilters}</Boundary>
      </PaginatedHeader>
      <Boundary>
        {expanded && (
          <Helps
            offset={offset}
            rows={rows}
            amount={amount}
            order={order}
            setAmount={setAmount}
            setCount={setCount}
            params={queryParams}
            name={name}
          />
        )}
      </Boundary>
    </>
  );
};
