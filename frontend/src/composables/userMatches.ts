import type {
  TPlayerMatchHistoryGameDto,
  TPlayerMatchHistoryResultDto,
} from 'src/types';

export type TPlayerMatch = {
  selectedGame: TPlayerMatchHistoryGameDto;
  results: TPlayerMatchHistoryResultDto[];
};

export type TMatchOutcome = 'ahead' | 'tied' | 'behind' | 'unranked';

export type THeadToHeadMatch = TPlayerMatch & {
  playerResult: TPlayerMatchHistoryResultDto;
  opponentResult: TPlayerMatchHistoryResultDto;
  outcome: TMatchOutcome;
};

export type TPlayerMatchFilters = {
  opponentId?: number | null;
  gameId?: number | null;
  seasonYear?: number | null;
};

export type TPlayerMatchFilterOptions = {
  opponents: { id: number; name: string }[];
  games: { id: number; name: string }[];
  years: number[];
};

export function getPlayerMatchHistory(
  matches: TPlayerMatchHistoryGameDto[],
  profileId?: number
): TPlayerMatch[] {
  if (profileId == null) return [];

  return matches
    .map((selectedGame) => ({
      selectedGame,
      results: selectedGame.results ?? [],
    }))
    .filter(({ results }) =>
      results.some((result) => result.player_profile === profileId)
    )
    .sort((a, b) => {
      const dateDifference =
        new Date(b.selectedGame.created_at ?? 0).getTime() -
        new Date(a.selectedGame.created_at ?? 0).getTime();
      return dateDifference || b.selectedGame.id - a.selectedGame.id;
    });
}

export function getPlayerMatchFilterOptions(
  matches: TPlayerMatch[],
  profileId: number
): TPlayerMatchFilterOptions {
  const opponents = new Map<number, string>();
  const games = new Map<number, string>();
  const years = new Set<number>();

  matches.forEach(({ selectedGame, results }) => {
    games.set(
      selectedGame.game,
      selectedGame.game_name || `Game #${selectedGame.game}`
    );
    if (Number.isInteger(selectedGame.season_year)) {
      years.add(selectedGame.season_year as number);
    }
    results.forEach((result) => {
      if (result.player_profile !== profileId) {
        opponents.set(
          result.player_profile,
          result.player_profile_name || `Player #${result.player_profile}`
        );
      }
    });
  });

  return {
    opponents: Array.from(opponents.entries())
      .map(([id, name]) => ({ id, name }))
      .sort((a, b) => a.name.localeCompare(b.name)),
    games: Array.from(games.entries())
      .map(([id, name]) => ({ id, name }))
      .sort((a, b) => a.name.localeCompare(b.name)),
    years: Array.from(years).sort((a, b) => b - a),
  };
}

export function filterPlayerMatches(
  matches: TPlayerMatch[],
  filters: TPlayerMatchFilters
): TPlayerMatch[] {
  return matches.filter(({ selectedGame, results }) => {
    if (filters.gameId != null && selectedGame.game !== filters.gameId) {
      return false;
    }
    if (
      filters.seasonYear != null &&
      selectedGame.season_year !== filters.seasonYear
    ) {
      return false;
    }
    if (
      filters.opponentId != null &&
      !results.some((result) => result.player_profile === filters.opponentId)
    ) {
      return false;
    }
    return true;
  });
}

export function getHeadToHeadMatches(
  matches: TPlayerMatch[],
  profileId: number,
  opponentId?: number | null
): THeadToHeadMatch[] {
  if (opponentId == null) return [];

  return matches.flatMap(({ selectedGame, results }) => {
    const playerResult = results.find(
      (result) => result.player_profile === profileId
    );
    const opponentResult = results.find(
      (result) => result.player_profile === opponentId
    );
    if (!playerResult || !opponentResult) return [];

    let outcome: TMatchOutcome = 'unranked';
    if (playerResult.position != null && opponentResult.position != null) {
      outcome =
        playerResult.position === opponentResult.position
          ? 'tied'
          : playerResult.position < opponentResult.position
          ? 'ahead'
          : 'behind';
    }

    return [{ selectedGame, results, playerResult, opponentResult, outcome }];
  });
}