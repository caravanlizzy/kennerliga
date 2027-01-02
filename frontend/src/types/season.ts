import type { AvatarShape } from './avatar';

export type TSeasonProgressMetric = {
  current: number;
  total: number;
  missing: number;
};

export type TSeasonProgress = {
  percentage: number;
  picks: TSeasonProgressMetric;
  bans: TSeasonProgressMetric;
  reports: TSeasonProgressMetric;
};

export type TSeasonDto = {
  id: number;
  year: number;
  month: number;
  name?: string;
  status?: string;
  is_completed?: boolean;
  progress?: TSeasonProgress;
};

export type TProfileSeasonHistoryDto = {
  id: number;
  season: number;
  profile: number;
  season_details: Pick<TSeasonDto, 'id' | 'year' | 'month' | 'name' | 'status'>;
  league: { id: number; level: number } | null;
  league_position: number | null;
  league_position_display: string | null;
};

/** Mirrors `SeasonViewSet.league_winners`. */
export type TSeasonLeagueWinners = {
  season: { id: number; name: string; status: string };
  winners: Array<{
    league: { id: number; level: number };
    winner: {
      profile_id: number;
      profile_name: string;
      username: string | null;
      avatar_shape?: AvatarShape;
      avatar_color?: string;
    } | null;
    league_points: string | number | null;
  }>;
};

/** Mirrors `SeasonViewSet.current_champion`. */
export type TCurrentChampion = {
  username: string;
  season_id: number;
  season_name: string;
  profile_id: number;
  profile_name: string;
  league_points: string | number;
};
