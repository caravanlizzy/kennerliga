import { AxiosResponse } from 'axios';
import { api } from 'boot/axios';
import {
  TSeasonDto,
  TSeasonParticipantDto,
  TLeagueDto,
  TLiveEvent,
  TSeasonLeagueWinners,
  TProfileSeasonHistoryDto,
} from 'src/types';
import { unwrapList } from 'src/services/httpTypes';

export async function registerForSeason(
  seasonId: number
): Promise<AxiosResponse | undefined> {
  try {
    return await api.post('/season/register/', { season_id: seasonId });
  } catch (error) {
    console.error(error);
  }
}

export async function fetchRegistrationStatus(): Promise<{
  has_open_season: boolean;
  registered: boolean;
  season_id: number | null;
}> {
  try {
    const { data } = await api.get('/season/seasons/registration-status/');
    return data;
  } catch (error) {
    console.error('Failed to fetch registration status:', error);
    return { has_open_season: false, registered: false, season_id: null };
  }
}

export async function fetchIsRegisteredForSeason(
  seasonId?: number
): Promise<boolean> {
  try {
    const params = seasonId ? { season: seasonId } : {};
    const { data } = await api.get('/season/seasons/registration-status/', {
      params,
    });
    return data.registered;
  } catch (error) {
    console.log(error);
    return false;
  }
}

export async function fetchOpenSeasonParticipants(
  includePrevUnregistered = false
): Promise<TSeasonParticipantDto[]> {
  try {
    // 1. Find the season that is currently 'OPEN' (registration phase)
    const { data } = await api.get('/season/seasons/', {
      params: { status: 'OPEN' },
    });
    const seasons = unwrapList<TSeasonDto>(data);
    const openSeason = seasons.length > 0 ? seasons[0] : null;

    if (!openSeason) {
      console.error('No open season found.');
      return [];
    }

    // 2. Fetch participants for that specific season
    return await fetchSeasonParticipants(openSeason.id, {
      includePrevUnregistered,
    });
  } catch (error) {
    console.error('Failed to fetch open season participants:', error);
    return []; // safe fallback
  }
}

export async function fetchSeason(
  seasonId: number
): Promise<TSeasonDto | undefined> {
  try {
    const { data } = await api.get(`/season/seasons/${seasonId}/`);
    return data;
  } catch (error) {
    console.error('Error fetching season: ' + seasonId, error);
  }
}

export async function openSeason(seasonId: number): Promise<void> {
  await api.post(`/season/seasons/${seasonId}/open-registration/`);
}

export async function startSeason(seasonId: number): Promise<void> {
  await api.post(`/season/seasons/${seasonId}/start-season/`);
}

export async function fillLeagues(seasonId: number): Promise<void> {
  await api.post(`/season/seasons/${seasonId}/fill-leagues/`);
}

export type TLeaguePreviewMember = {
  profile: number;
  profile_name: string;
  username: string | null;
  prev_league?: number | null;
  prev_position?: number | null;
};

export type TLeaguePreview = {
  leagues: { level: number; size: number; members: TLeaguePreviewMember[] }[];
  newcomers: {
    profile: number;
    profile_name: string;
    username: string | null;
  }[];
};

/**
 * Read-only preview of how the given (not-yet-registered) profile ids would be
 * distributed into leagues, without persisting anything. Used to pre-fill the
 * "Create Season" form before it is actually submitted.
 */
export async function previewLeagues(
  profileIds: number[]
): Promise<TLeaguePreview> {
  const { data } = await api.post(
    '/season/season-participants/preview-leagues/',
    {
      profile_ids: profileIds,
    }
  );
  return data;
}

export async function fetchCurrentSeasonId(): Promise<number | null> {
  try {
    const { data } = await api.get('/season/current/');
    return data.id ?? null;
  } catch (error) {
    console.error('Error fetching current season ID:', error);
    return null;
  }
}

export type TCurrentChampionResponse = {
  username: string;
  season_name: string;
  season_id: number;
  profile_id?: number;
  profile_name?: string;
  league_points?: number;
};

export async function fetchCurrentChampion(): Promise<TCurrentChampionResponse | null> {
  try {
    const { data } = await api.get<TCurrentChampionResponse>(
      '/season/seasons/current-champion/'
    );
    return data || null;
  } catch (error) {
    console.error('Failed to fetch current champion:', error);
    return null;
  }
}
/** Backend helpers */
// find-or-create season
export async function createSeason(
  targetYear: number,
  targetMonth: number
): Promise<TSeasonDto> {
  const { data: seasons } = await api.get<TSeasonDto[]>('/season/seasons/');
  let season = Array.isArray(seasons)
    ? seasons.find(
        (s: TSeasonDto) => s.year === targetYear && s.month === targetMonth
      )
    : null;

  if (!season) {
    const res = await api.post<TSeasonDto>('/season/seasons/', {
      year: targetYear,
      month: targetMonth,
      status: 'DONE',
    });
    season = res.data;
  }
  return season as TSeasonDto; // { id, year, month, ... }
}

export async function fetchSeasonParticipants(
  seasonId: number,
  opts?: { includePrevUnregistered?: boolean }
): Promise<TSeasonParticipantDto[]> {
  // Season detail should include participants array
  const { data } = await api.get('/season/season-participants/', {
    params: {
      season: seasonId,
      include_prev_unregistered: opts?.includePrevUnregistered || undefined,
    },
  });
  return unwrapList<TSeasonParticipantDto>(data);
}

export type TProjectedLeagueMember = {
  id?: number | null;
  profile: number;
  profile_name: string;
  username: string | null;
  prev_league?: number | null;
  prev_position?: number | null;
};

export type TProjectedLeague = {
  level: number;
  size: number;
  members: TProjectedLeagueMember[];
};

export type TProjectedLeaguesResponse = {
  season: { id: number; name: string; status: string } | null;
  leagues: TProjectedLeague[];
  newcomers: TProjectedLeagueMember[];
  active_participants: TProjectedLeagueMember[];
  missing_participants: TProjectedLeagueMember[];
  unprojected_participants: TProjectedLeagueMember[];
};

export async function fetchProjectedLeagues(
  seasonId?: number
): Promise<TProjectedLeaguesResponse> {
  try {
    const { data } = await api.get(
      '/season/season-participants/projected-leagues/',
      {
        params: { season: seasonId || undefined },
      }
    );
    return {
      season: data?.season ?? null,
      leagues: unwrapList<TProjectedLeague>(data?.leagues),
      newcomers: unwrapList<TProjectedLeagueMember>(data?.newcomers),
      active_participants: unwrapList<TProjectedLeagueMember>(
        data?.active_participants
      ),
      missing_participants: unwrapList<TProjectedLeagueMember>(
        data?.missing_participants
      ),
      unprojected_participants: unwrapList<TProjectedLeagueMember>(
        data?.unprojected_participants
      ),
    };
  } catch (error) {
    console.error('Failed to fetch projected leagues:', error);
    return {
      season: null,
      leagues: [],
      newcomers: [],
      active_participants: [],
      missing_participants: [],
      unprojected_participants: [],
    };
  }
}

export async function fetchLeaguesBySeason(
  seasonId: number
): Promise<TLeagueDto[]> {
  try {
    const { data } = await api.get('/league/leagues/', {
      params: { season: seasonId },
    });
    return unwrapList<TLeagueDto>(data);
  } catch (error) {
    console.error('Error fetching leagues by season:', error);
    throw error; // Re-throw the error to let the caller handle it
  }
}

export async function fetchAvailableYears(): Promise<number[]> {
  try {
    const { data } = await api.get('/season/seasons/');
    const seasons = unwrapList<TSeasonDto>(data);
    const years = seasons.map((s) => s.year);
    return Array.from(new Set(years)).sort(
      (a, b) => (b as number) - (a as number)
    );
  } catch (error) {
    console.error('Error fetching available years:', error);
    return [new Date().getFullYear()];
  }
}

type ProfileLike = { id: number } | number;

export async function ensureParticipants(
  seasonId: number,
  profiles: ProfileLike[]
): Promise<TSeasonParticipantDto[]> {
  // Normalize incoming profiles to a unique list of numeric IDs, preserving order
  const incomingIds = Array.from(
    new Set(
      (profiles || [])
        .map((p) => (typeof p === 'number' ? p : p?.id))
        .filter((id): id is number => Number.isInteger(id))
    )
  );

  // Fetch existing participants and index by profile id
  const existing = await fetchSeasonParticipants(seasonId);
  const byProfile: Record<number, TSeasonParticipantDto> = {};
  for (const sp of existing) {
    const pid = sp.profile;
    if (pid != null) byProfile[pid] = sp;
  }

  // Set rank for each participant based on order in incomingIds
  for (let i = 0; i < incomingIds.length; i++) {
    const pid = incomingIds[i];
    const rank = i + 1;
    if (byProfile[pid]) {
      if (byProfile[pid].rank !== rank) {
        await api.patch(`/season/season-participants/${byProfile[pid].id}/`, {
          rank,
        });
      }
    } else {
      await api.post('/season/season-participants/', {
        season: seasonId,
        profile: pid,
        rank,
      });
    }
  }

  // Return the updated list
  return await fetchSeasonParticipants(seasonId);
}

export async function fetchLiveActionEvents(
  params?: number | { seasonId?: number; leagueId?: number }
): Promise<TLiveEvent[]> {
  try {
    let queryParams: Record<string, number> = {};
    if (typeof params === 'number') {
      queryParams = { season_id: params };
    } else if (params) {
      if (params.seasonId) queryParams.season_id = params.seasonId;
      if (params.leagueId) queryParams.league_id = params.leagueId;
    }
    const { data } = await api.get('/season/live-events/', {
      params: queryParams,
    });
    return unwrapList<TLiveEvent>(data);
  } catch (error) {
    console.error('Error fetching live action events:', error);
    return [];
  }
}

export async function fetchSeasons(params?: {
  year?: number;
  status?: string;
}): Promise<TSeasonDto[]> {
  try {
    const { data } = await api.get('/season/seasons/', {
      params: { ...params },
    });
    return unwrapList<TSeasonDto>(data);
  } catch (error) {
    console.error('Error fetching seasons:', error);
    return [];
  }
}

export async function createLeagueForSeason(
  seasonId: number,
  level: number,
  seasonParticipants: TSeasonParticipantDto[],
  memberProfileIds: number[]
): Promise<TLeagueDto> {
  // map chosen PlayerProfile IDs -> SeasonParticipant IDs preserving memberProfileIds order
  const spByProfile = new Map<number, number>();
  for (const sp of seasonParticipants) {
    if (sp.profile != null) {
      spByProfile.set(sp.profile, sp.id);
    }
  }
  const spIds = memberProfileIds
    .map((pid) => spByProfile.get(pid))
    .filter((id): id is number => id != null);

  const payload: {
    season: number;
    level: number;
    member_ids: number[];
    active_player?: number;
  } = {
    season: seasonId,
    level,
    member_ids: spIds,
  };
  if (spIds.length > 0) {
    payload.active_player = spIds[0];
  }

  const { data } = await api.post('/league/leagues/', payload);
  return data;
}

/**
 * Every season a profile has taken part in, newest first as the API orders
 * them. Each row carries `season_details`, so callers don't need a second
 * request per season.
 */
export async function fetchParticipantsForProfile(
  profileId: number
): Promise<(TSeasonParticipantDto & { season_details?: TSeasonDto })[]> {
  const { data } = await api.get('season/season-participants/', {
    params: { profile: profileId },
  });
  return unwrapList<TSeasonParticipantDto & { season_details?: TSeasonDto }>(
    data
  );
}

export async function fetchProfileSeasonHistory(
  profileId: number
): Promise<TProfileSeasonHistoryDto[]> {
  const { data } = await api.get<TProfileSeasonHistoryDto[]>(
    'season/season-participants/profile-history/',
    { params: { profile: profileId } }
  );
  return data;
}

export async function addSeasonParticipant(
  seasonId: number,
  profileId: number
): Promise<TSeasonParticipantDto> {
  const { data } = await api.post('/season/season-participants/', {
    season: seasonId,
    profile: profileId,
  });
  return data;
}

export async function removeSeasonParticipant(
  participantId: number
): Promise<void> {
  await api.delete(`/season/season-participants/${participantId}/`);
}

/** Per-league winners of a completed season (`SeasonViewSet.league_winners`). */
export async function fetchSeasonLeagueWinners(
  seasonId: number
): Promise<TSeasonLeagueWinners> {
  const { data } = await api.get<TSeasonLeagueWinners>(
    `season/seasons/${seasonId}/league-winners/`
  );
  return data;
}
