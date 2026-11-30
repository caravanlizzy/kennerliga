import { api } from 'boot/axios';
import {
  TGameDetailedStatistics,
  TGameLeaderboard,
  TGameStatSummary,
  TPopularGames,
  TStatisticsOverview,
  TWinSuggestion,
  TYearLeaderboard,
} from 'src/types';

export type TStatisticsFilters = {
  years?: number[];
  playerCounts?: string[];
  minGames?: number;
  unifyRelated?: boolean;
  window?: number;
  topN?: number;
};

function toQueryParams(
  filters?: TStatisticsFilters
): Record<string, string | number> {
  const params: Record<string, string | number> = {};
  if (filters?.years && filters.years.length > 0) {
    params.years = filters.years.join(',');
  }
  if (filters?.playerCounts && filters.playerCounts.length > 0) {
    params.player_count = filters.playerCounts.join(',');
  }
  if (filters?.minGames !== undefined) {
    params.min_games = filters.minGames;
  }
  if (filters?.unifyRelated !== undefined) {
    params.unify_related = filters.unifyRelated ? 1 : 0;
  }
  if (filters?.window !== undefined) {
    params.window = filters.window;
  }
  if (filters?.topN !== undefined) {
    params.top_n = filters.topN;
  }
  return params;
}

export async function fetchStatisticsOverview(
  filters?: TStatisticsFilters
): Promise<TStatisticsOverview | null> {
  try {
    const { data } = await api.get<TStatisticsOverview>(
      'statistics/overview/',
      {
        params: toQueryParams(filters),
      }
    );
    return data;
  } catch (e) {
    console.log(e);
    return null;
  }
}

export async function fetchGameStatsList(
  years?: number[],
  playerCounts?: string[]
): Promise<TGameStatSummary[]> {
  try {
    const params: Record<string, string> = {};
    if (years && years.length > 0) {
      params.years = years.join(',');
    }
    if (playerCounts && playerCounts.length > 0) {
      params.player_count = playerCounts.join(',');
    }
    const { data } = await api.get<TGameStatSummary[]>('statistics/games/', {
      params,
    });
    return data;
  } catch (e) {
    console.log(e);
    return [];
  }
}

export async function fetchPopularGames(
  years?: number[],
  playerCounts?: string[]
): Promise<TPopularGames | null> {
  try {
    const params: Record<string, string> = {};
    if (years && years.length > 0) {
      params.years = years.join(',');
    }
    if (playerCounts && playerCounts.length > 0) {
      params.player_count = playerCounts.join(',');
    }
    const { data } = await api.get<TPopularGames>('statistics/games/popular/', {
      params,
    });
    return data;
  } catch (e) {
    console.log(e);
    return null;
  }
}

export async function fetchGameLeaderboard(
  gameId: number,
  years?: number[],
  playerCounts?: string[],
  minGames?: number
): Promise<TGameLeaderboard | null> {
  try {
    const params: Record<string, string | number> = {};
    if (years && years.length > 0) {
      params.years = years.join(',');
    }
    if (playerCounts && playerCounts.length > 0) {
      params.player_count = playerCounts.join(',');
    }
    if (minGames !== undefined) {
      params.min_games = minGames;
    }
    const { data } = await api.get<TGameLeaderboard>(
      `statistics/games/${gameId}/leaderboard/`,
      { params }
    );
    return data;
  } catch (e) {
    console.log(e);
    return null;
  }
}

export async function fetchGameDetailedStatistics(
  gameId: number,
  years?: number[],
  playerCounts?: string[],
  minGames?: number,
  unifyRelated?: boolean
): Promise<TGameDetailedStatistics | null> {
  try {
    const params: Record<string, string | number> = {};
    if (years && years.length > 0) {
      params.years = years.join(',');
    }
    if (playerCounts && playerCounts.length > 0) {
      params.player_count = playerCounts.join(',');
    }
    if (minGames !== undefined) {
      params.min_games = minGames;
    }
    if (unifyRelated !== undefined) {
      params.unify_related = unifyRelated ? 1 : 0;
    }
    const { data } = await api.get<TGameDetailedStatistics>(
      `statistics/games/${gameId}/details/`,
      { params }
    );
    return data;
  } catch (e) {
    console.log(e);
    return null;
  }
}

/**
 * Games `profileId` has played, ranked by their estimated chance to beat the
 * other members of `leagueId` (best first).
 */
export async function fetchWinSuggestions(
  leagueId: number,
  profileId: number
): Promise<TWinSuggestion[]> {
  try {
    const { data } = await api.get<TWinSuggestion[]>(
      `statistics/leagues/${leagueId}/win-suggestions/`,
      { params: { profile: profileId } }
    );
    return data;
  } catch (e) {
    console.log(e);
    return [];
  }
}

/**
 * Matchup stats for a single game against the members of `leagueId`.
 */
export async function fetchGameWinStats(
  leagueId: number,
  gameId: number,
  profileId?: number
): Promise<TWinSuggestion | null> {
  try {
    const params: Record<string, number> = { game: gameId };
    if (profileId) {
      params.profile = profileId;
    }
    const { data } = await api.get<TWinSuggestion>(
      `statistics/leagues/${leagueId}/win-suggestions/`,
      { params }
    );
    return data;
  } catch (e) {
    console.log(e);
    return null;
  }
}

/** Hall-of-fame style placement tallies for a whole year or all-time. */
export async function fetchYearLeaderboard(
  year: number | 'all'
): Promise<TYearLeaderboard> {
  const { data } = await api.get<TYearLeaderboard>('leaderboard/', {
    params: { year },
  });
  return data;
}
