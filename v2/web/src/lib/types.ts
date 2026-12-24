export interface Me {
	id: number;
	username: string;
	email: string;
	email_verified: boolean;
	timezone: string;
	can_enter_results: boolean;
}

export interface Nation {
	id: number;
	name: string;
	flag_code: string;
}

export interface Competition {
	id: number;
	name: string;
	year: number;
	state: 'upcoming' | 'active' | 'archived';
	ranking_deadline: string | null;
}

export interface Score {
	home_score: number;
	away_score: number;
	home_tries: number;
	away_tries: number;
}

export type Bonus = '' | 'offensive' | 'defensive';

export interface MatchBet extends Score {
	home_bonus: Bonus;
	away_bonus: Bonus;
	surprise_accepted: boolean;
	points: number | null;
}

/** Points de chaque élément du pari, sans les zéros. */
export type BetDetails = Partial<
	Record<
		| 'outcome'
		| 'gap_exact'
		| 'gap_close'
		| 'home_score'
		| 'away_score'
		| 'home_tries'
		| 'away_tries'
		| 'home_bonus'
		| 'away_bonus'
		| 'surprise',
		number
	>
>;

export interface Match {
	id: number;
	competition: number;
	stage: string;
	kickoff: string;
	status: 'scheduled' | 'finished' | 'cancelled';
	is_open: boolean;
	bets_visible: boolean;
	home: Nation;
	away: Nation;
	home_score: number | null;
	away_score: number | null;
	home_tries: number | null;
	away_tries: number | null;
	surprise: { text: string; gain: number; loss: number; happened: boolean | null } | null;
	odds: { home: number; draw: number; away: number } | null;
	my_bet: (MatchBet & { details: BetDetails | null }) | null;
}

export interface PastMatch extends Score {
	id: number;
	kickoff: string;
	home: string;
	away: string;
}

/** Moyennes par match, null sans match enregistré. */
export interface TeamForm {
	matches: PastMatch[];
	scored: number | null;
	conceded: number | null;
	tries: number | null;
}

export interface MatchStats {
	home: TeamForm;
	away: TeamForm;
	meetings: {
		since: number | null;
		home_wins: number;
		draws: number;
		away_wins: number;
		matches: PastMatch[];
	};
}

export interface PlayerBet extends MatchBet {
	username: string;
}

export interface RankingBet {
	username: string;
	nations: number[];
	grand_slam: boolean;
	lost_every_match: boolean;
	points: number | null;
}

export interface Standing {
	nation: Nation;
	played: number;
	won: number;
	drawn: number;
	lost: number;
	difference: number;
	points: number;
}

export interface LeaderboardRow {
	rank: number;
	/** Rang avant le dernier match, null s'il n'y a rien à comparer. */
	previous_rank: number | null;
	username: string;
	points: number;
	correct_outcomes: number;
	exact_gaps: number;
}

export interface Page<T> {
	count: number;
	next: string | null;
	results: T[];
}

export interface Circle {
	id: number;
	name: string;
	owner: string;
	is_owner: boolean;
	invite_code?: string;
	members: { id: number; username: string; joined_at: string }[];
}

export interface JoinRequest {
	id: number;
	username: string;
	created_at: string;
}

export interface Invitation {
	name: string;
	owner: string;
	state: 'none' | 'pending' | 'member';
}

/** Points match par match. Les listes `points` suivent l'ordre de `matches`. */
export interface Progress {
	matches: {
		id: number;
		kickoff: string;
		home: Nation;
		away: Nation;
		home_score: number;
		away_score: number;
		/** Moyenne des paris du groupe, null si personne n'a parié. */
		average: number | null;
	}[];
	players: ProgressPlayer[];
}

export interface ProgressPlayer {
	username: string;
	points: (number | null)[];
	/** Points du pari sur le classement final, null avant la fin du tournoi. */
	ranking: number | null;
}
