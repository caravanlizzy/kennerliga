import type { TMatchResultDto } from './result';

export type TPlatform = {
  id: number;
  name: string;
};

export type TGameDto = {
  id: number;
  name: string;
  short_name: string;
  platform: number;
  selectable?: boolean;
  min_players?: number;
  max_players?: number;
};

export type TGameOptionChoice = {
  id: number | string;
  name: string;
};

export type TGameOptionChoiceDto = {
  id: number;
  name: string;
  option: number;
};

export type TFullGameConditionDto = {
  negate?: boolean;
  depends_on_option?: number | { id: number };
  expected_value?: unknown;
  expected_choice?: number | { id: number };
};

export type TFullGameAvailabilityGroupDto = {
  conditions?: TFullGameConditionDto[];
};

export type TFullGameOptionDto = {
  id: number;
  name: string;
  game: number;
  has_choices: boolean;
  choices?: TGameOptionChoiceDto[];
  availability_groups?: TFullGameAvailabilityGroupDto[];
};

export type TFullGameDto = {
  id: number;
  name: string;
  short_name: string;
  platform: number;
  selectable?: boolean;
  min_players?: number;
  max_players?: number;
  related_games?: number[];
  options: TFullGameOptionDto[];
};

export type TGameOption = {
  id: number | string;
  title: string;
  hasChoices: boolean;
  choices: TGameOptionChoice[];
  onlyIfOption?: number | string;
  onlyIfChoice?: number | string;
  onlyIfValue?: boolean;
};

export type TGameOptionDto = {
  id: number;
  name: string;
  game: number;
  has_choices?: boolean;
  only_if_option?: number;
  only_if_choice?: number;
  only_if_value?: boolean;
  choices?: TGameOptionChoiceDto[];
};

export type TSelectedGameOptionDto = {
  id: number;
  selected_game: number;
  game_option?: TGameOptionDto;
  choice?: TGameOptionChoiceDto;
  value?: boolean;
};

export type TGameInformation = {
  game: TFullGameDto;
  options: TFullGameOptionDto[];
};

export type TGameSelection = {
  game: TGameDto;
  selectedOptions: TSelectedGameOptionPayload[];
  profileId: number;
  leagueId: number;
};

export type TSelectedGameDto = {
  id: number;
  profile: number;
  game: number;
  game_name?: string;
  platform_name?: string;
  game_link?: string;
  league: number;
  league_id?: number;
  league_level?: number;
  season_id?: number;
  season_name?: string;
  season_year?: number;
  selected_options: TSelectedGameOptionDto[];
  created_at?: string;
  successfully_banned?: boolean;
  has_points?: boolean;
  results_uploaded?: boolean;
  results?: TMatchResultDto[];
};

export type TPlayerMatchHistoryResultDto = Pick<
  TMatchResultDto,
  'id' | 'player_profile' | 'player_profile_name' | 'points' | 'position'
>;

export type TPlayerMatchHistoryGameDto = {
  id: number;
  game: number;
  game_name: string;
  created_at: string;
  league_level: number;
  season_id: number | null;
  season_name: string | null;
  season_year: number | null;
  results: TPlayerMatchHistoryResultDto[];
};

export type TPlayerMatchHistoryFilters = {
  opponents: { id: number; name: string }[];
  games: { id: number; name: string }[];
  years: number[];
};

export type TPlayerMatchHistorySummary = {
  matches: number;
  ahead: number;
  tied: number;
  behind: number;
  unranked: number;
};

export type TPlayerMatchHistoryResponse = {
  count: number;
  next: string | null;
  previous: string | null;
  results: TPlayerMatchHistoryGameDto[];
  filter_options: TPlayerMatchHistoryFilters;
  summary: TPlayerMatchHistorySummary;
};

export type TSelectedGameDtoPayload = {
  game: number;
  selected_options: {
    selected_game: number;
    game_option_id: number;
    choice_id?: number;
    value?: boolean | null;
  }[];
  profile: number;
  league: number;
};

export type TSelectedGameOptionPayload = {
  game_option: number;
  selected_game: number;
  value?: boolean;
  choice?: TGameOptionChoiceDto;
};

export type TBanDecisionDtoPayload = {
  profileId: string | number;
  selectedGameId?: number;
  leagueId: number;
  skip?: boolean;
};

export type TFaction = {
  name: string;
  level: number;
};

export type TTieBreaker = {
  name: string;
  higher_wins: boolean;
};

export type TWinConditionType = 'POINTS' | 'OPTION';

export type TWinConditionOption = {
  name: string;
};

export type TWinCondition = {
  name: string;
  condition_type: TWinConditionType;
  options: TWinConditionOption[];
  tieBreakers: TTieBreaker[];
};

export type TResultConfig = {
  id?: number;
  game?: number;
  hasPoints: boolean;
  isAsymmetric: boolean;
  startingPointSystem: number | null;
  hasStartingPlayerOrder: boolean;
  factions?: TFaction[];
  winConditions?: TWinCondition[];
};

export type TResultConfigDto = {
  id: number;
  game: number;
  is_asymmetric: boolean;
  has_starting_player_order: boolean;
  has_points: boolean;
  starting_points_system?: number | null;
  starting_points_system_id?: number | null;
  starting_points_system_code?: string;
  starting_points_system_description?: string;
};

/** Mirrors `StartingPointSystem` (code + human description). */
export type TStartingPointSystemDto = {
  id: number;
  code: string;
  description: string;
};

export type TFactionDto = {
  id: number;
  game: number;
  name: string;
  level: number;
};

export type TTieBreakerDto = {
  id: number;
  name: string;
  order: number;
  higher_wins: boolean;
  win_condition: number;
};

export type TWinConditionOptionDto = {
  id: number;
  name: string;
  order: number;
  win_condition: number;
};

export type TWinConditionDto = {
  id: number;
  name: string;
  condition_type: TWinConditionType;
  order: number;
  result_config: number;
  options: TWinConditionOptionDto[];
  tie_breakers: TTieBreakerDto[];
};
