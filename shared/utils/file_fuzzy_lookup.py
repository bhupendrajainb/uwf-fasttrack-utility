"""
Fuzzy-match replay filenames against CSV Asset Episode Name entries.

Handles typos and partial names by fuzzy-matching team tokens, e.g.:
  WORLDCUP_Match_Replay_Csta_de_Marfil_Ecador
    -> WORLDCUP_Match_Replay_Costa_de_Marfil_Ecuador
"""

from __future__ import annotations

import argparse
import csv
import logging
import re
import unicodedata
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path
from typing import Literal

logger = logging.getLogger(__name__)

DEFAULT_FILE_PREFIX = "WORLDCUP_Match_Replay_"
FILE_PREFIX = DEFAULT_FILE_PREFIX  # backward-compatible module default

_TEST_TOKEN_RE = re.compile(r"(^|_)test(_|$)", re.I)
_DELIVERY_LOCALE_RE = re.compile(
    r"^(?P<base>.+)_(?P<id>[a-zA-Z0-9]+)_(?P<locale>[a-z]{2}-[A-Z]{2})$",
    re.I,
)


@dataclass(frozen=True)
class LookupConfig:
    """Column names and matching thresholds (override for other leagues/prefixes)."""

    file_prefix: str = DEFAULT_FILE_PREFIX
    episode_column: str = "Asset Episode Name"
    dsid_column: str = "DSID"
    audio_column: str = "Audio"
    min_score: float = 0.7  # fuzzy_team cutoff (0–1)
    min_confidence: float = 70.0  # auto-rename when confidence is at or above this (0–100)
    min_review_confidence: float = 50.0  # surface suggestion when confidence is in [this, min_confidence)


DEFAULT_LOOKUP_CONFIG = LookupConfig()

LookupStatus = Literal["auto", "needs_review", "no_match"]


@dataclass(frozen=True)
class FileRenameLookupResult:
    """
    Outcome of a file rename lookup.

    - auto: high-confidence match; safe to rename automatically
    - needs_review: plausible match below auto threshold; return suggestion for manual decision
    - no_match: no usable match
    """

    status: LookupStatus
    source_filename: str
    new_filename: str = ""
    confidence: float = 0.0
    matched_episode: str = ""

    @property
    def rename_required(self) -> bool:
        return self.status == "auto"

    @property
    def has_suggestion(self) -> bool:
        return self.status in ("auto", "needs_review") and bool(self.new_filename)

    @classmethod
    def no_match(cls, source_filename: str) -> FileRenameLookupResult:
        return cls(status="no_match", source_filename=source_filename)

    @classmethod
    def auto(
        cls,
        source_filename: str,
        new_filename: str,
        confidence: float,
        matched_episode: str,
    ) -> FileRenameLookupResult:
        return cls(
            status="auto",
            source_filename=source_filename,
            new_filename=new_filename,
            confidence=confidence,
            matched_episode=matched_episode,
        )

    @classmethod
    def needs_review(
        cls,
        source_filename: str,
        new_filename: str,
        confidence: float,
        matched_episode: str,
    ) -> FileRenameLookupResult:
        return cls(
            status="needs_review",
            source_filename=source_filename,
            new_filename=new_filename,
            confidence=confidence,
            matched_episode=matched_episode,
        )

    def as_tuple(self) -> tuple[bool, str]:
        """Backward-compatible (rename_required, new_filename)."""
        return self.rename_required, self.new_filename

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "source_filename": self.source_filename,
            "new_filename": self.new_filename,
            "confidence": round(self.confidence, 1),
            "matched_episode": self.matched_episode,
            "rename_required": self.rename_required,
        }


@dataclass
class ParsedReplay:
    team1: str
    team2: str
    suffix: str | None
    confidence: float
    is_test: bool = False

    @property
    def team_pair(self) -> frozenset[str]:
        return frozenset({self.team1, self.team2})


@dataclass
class CatalogReplay:
    """One catalog row keyed by CSV episode name (not an S3 object key)."""

    episode_name: str
    team1: str
    team2: str
    suffix: str | None
    is_test: bool

    @property
    def key(self) -> str:
        """Backward-compatible alias."""
        return self.episode_name

    @property
    def team_pair(self) -> frozenset[str]:
        return frozenset({self.team1, self.team2})


S3Replay = CatalogReplay  # backward-compatible alias


# --- CSV / filename helpers ---------------------------------------------------


def _csv_cell(record: dict, column: str) -> str:
    return (record.get(column) or "").strip()


def _episode_names_from_csv(
    csv_records: list[dict],
    config: LookupConfig,
) -> list[str]:
    return [
        name
        for rec in csv_records
        if (name := _csv_cell(rec, config.episode_column)).startswith(config.file_prefix)
    ]


def _filename_extension(filename: str) -> str:
    if filename and "." in filename:
        return filename.rsplit(".", 1)[-1]
    return ""


def _format_dsid_filename(dsid: str, extension: str) -> str:
    return f"{dsid}.{extension}" if extension else dsid


def _is_test_token(text: str) -> bool:
    return bool(_TEST_TOKEN_RE.search(text))


def _classify_confidence(
    parsed: ParsedReplay,
    config: LookupConfig,
    filename: str,
) -> LookupStatus:
    if parsed.confidence >= config.min_confidence:
        return "auto"
    if parsed.confidence >= config.min_review_confidence:
        logger.info(
            "Fuzzy file rename lookup: confidence %.1f%% needs review "
            "(auto threshold %.1f%%, review threshold %.1f%%) for %s",
            parsed.confidence,
            config.min_confidence,
            config.min_review_confidence,
            filename,
        )
        return "needs_review"
    logger.info(
        "Fuzzy file rename lookup: confidence %.1f%% below review threshold %.1f%% for %s",
        parsed.confidence,
        config.min_review_confidence,
        filename,
    )
    return "no_match"


# --- Normalization & fuzzy matching -------------------------------------------


def _normalize_match_text(text: str) -> str:
    """Normalize Unicode and spacing so CSV/filename quirks still compare fairly."""
    text = unicodedata.normalize("NFKC", text or "")
    text = re.sub(r"[\u00a0\u2000-\u200b\u202f\u205f\u3000]", " ", text)
    return text.strip()


def _normalize_core_tokens(text: str) -> str:
    text = _normalize_match_text(text).replace(" ", "_").replace("-", "_")
    return re.sub(r"_+", "_", text).strip("_")


def normalize_input(
    name: str,
    config: LookupConfig = DEFAULT_LOOKUP_CONFIG,
) -> str:
    name = _normalize_match_text(name)
    if name.startswith(config.file_prefix):
        name = name[len(config.file_prefix):]
    name = re.sub(r"\.[^.]+$", "", name)
    match = _DELIVERY_LOCALE_RE.match(name)
    if match:
        name = match.group("base")
    return _normalize_core_tokens(name)


def _similarity(a: str, b: str) -> float:
    a = _normalize_core_tokens(a)
    b = _normalize_core_tokens(b)
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def _partial_ratio(hint: str, team: str) -> float:
    """
    Best ratio of `hint` against a same-length (or slightly longer) window in `team`.
    Helps when the hint is a truncated or typo'd substring of the canonical team token.
    """
    hint = _normalize_core_tokens(hint)
    team = _normalize_core_tokens(team)
    if not hint or not team:
        return 0.0
    if len(hint) > len(team):
        hint, team = team, hint
    best = 0.0
    max_window = min(len(team), len(hint) + 3)
    for window_size in range(len(hint), max_window + 1):
        for start in range(len(team) - window_size + 1):
            window = team[start : start + window_size]
            ratio = SequenceMatcher(None, hint, window).ratio()
            # Prefer windows closer to the hint length (avoid over-matching short hints).
            size_penalty = len(hint) / window_size
            best = max(best, ratio * size_penalty)
    return best


def _team_similarity(hint: str, team: str) -> float:
    """Combined full-string and partial similarity for one team token."""
    full = _similarity(hint, team)
    partial = _partial_ratio(hint, team)
    hint_n = _normalize_core_tokens(hint)
    team_n = _normalize_core_tokens(team)
    prefix_boost = 0.0
    if hint_n and team_n.startswith(hint_n):
        prefix_boost = len(hint_n) / len(team_n)
    elif hint_n and team_n.endswith(hint_n):
        prefix_boost = len(hint_n) / len(team_n) * 0.95
    return max(full, partial, prefix_boost)


def fuzzy_team(
    hint: str,
    teams: list[str],
    min_score: float = 0.7,
) -> tuple[str | None, float]:
    if not teams:
        return None, 0.0

    best_team: str | None = None
    best_score = 0.0
    for team in teams:
        score = _team_similarity(hint, team) * 100
        if score > best_score:
            best_score = score
            best_team = team

    if best_team and best_score >= min_score * 100:
        return best_team, best_score
    return None, best_score


def _strip_test(name: str) -> tuple[str, bool]:
    is_test = _is_test_token(name)
    clean = _TEST_TOKEN_RE.sub(r"\1\2", name)
    clean = re.sub(r"_+", "_", clean).strip("_")
    return clean, is_test


def _strip_suffix(core: str, suffixes: list[str]) -> tuple[str, str | None]:
    for suffix in suffixes:
        token = f"_{suffix}"
        if core.endswith(token):
            return core[: -len(token)], suffix
    return core, None


def _episode_core(
    name: str,
    suffixes: list[str],
    config: LookupConfig = DEFAULT_LOOKUP_CONFIG,
) -> str | None:
    basename = name.split("/")[-1]
    if not basename.startswith(config.file_prefix):
        return None
    core = basename[len(config.file_prefix):]
    core, _ = _strip_suffix(core, suffixes)
    return core


# --- Vocabulary building (teams & audio suffixes) -----------------------------


def build_suffixes_from_csv(
    csv_records: list[dict],
    config: LookupConfig = DEFAULT_LOOKUP_CONFIG,
) -> list[str]:
    suffixes = {
        _csv_cell(rec, config.audio_column)
        for rec in csv_records
        if _csv_cell(rec, config.audio_column)
    }
    return sorted(suffixes, key=len, reverse=True)


def infer_suffixes_from_episode_names(episode_names: list[str]) -> list[str]:
    names = sorted({name.strip() for name in episode_names if name.strip()})
    suffixes: set[str] = set()
    for left, right in ((a, b) for i, a in enumerate(names) for b in names[i + 1:]):
        if right.startswith(left + "_"):
            suffixes.add(right[len(left) + 1:])
        elif left.startswith(right + "_"):
            suffixes.add(left[len(right) + 1:])
    return sorted(suffixes, key=len, reverse=True)


def build_suffixes(
    episode_names: list[str],
    csv_records: list[dict] | None = None,
    config: LookupConfig = DEFAULT_LOOKUP_CONFIG,
) -> list[str]:
    suffixes = set(build_suffixes_from_csv(csv_records or [], config))
    suffixes.update(infer_suffixes_from_episode_names(episode_names))
    return sorted(suffixes, key=len, reverse=True)


def split_core(
    core: str,
    known_teams: set[str],
    left_counts: dict[str, int],
    right_counts: dict[str, int],
) -> tuple[str, str]:
    parts = core.split("_")

    for i in range(1, len(parts)):
        team1 = "_".join(parts[:i])
        team2 = "_".join(parts[i:])
        if team1 in known_teams and team2 in known_teams:
            return team1, team2

    for team in sorted(known_teams, key=len, reverse=True):
        if core.startswith(team + "_"):
            return team, core[len(team) + 1:]
        if core.endswith("_" + team):
            return core[: -(len(team) + 1)], team

    best: tuple[str, str] | None = None
    best_score = -1
    for i in range(1, len(parts)):
        team1 = "_".join(parts[:i])
        team2 = "_".join(parts[i:])
        score = left_counts.get(team1, 0) + right_counts.get(team2, 0)
        if score > best_score:
            best_score = score
            best = (team1, team2)
    if best and best_score > 0:
        return best

    if len(parts) == 2:
        return parts[0], parts[1]

    return "_".join(parts[:-1]), parts[-1]


def build_teams_from_episode_names(
    episode_names: list[str],
    suffixes: list[str],
    config: LookupConfig = DEFAULT_LOOKUP_CONFIG,
) -> list[str]:
    cores = [
        core for name in episode_names
        if (core := _episode_core(name, suffixes, config))
    ]
    if not cores:
        return []

    simple_cores = [core for core in cores if core.count("_") == 1]
    complex_cores = sorted(
        [core for core in cores if core.count("_") != 1],
        key=len,
        reverse=True,
    )

    known_teams: set[str] = set()
    left_counts: dict[str, int] = {}
    right_counts: dict[str, int] = {}

    for core in simple_cores + complex_cores:
        team1, team2 = split_core(core, known_teams, left_counts, right_counts)
        known_teams.add(team1)
        known_teams.add(team2)
        left_counts[team1] = left_counts.get(team1, 0) + 1
        right_counts[team2] = right_counts.get(team2, 0) + 1

    return sorted(known_teams)


def build_lookup_vocab(
    episode_names: list[str],
    csv_records: list[dict] | None = None,
    config: LookupConfig = DEFAULT_LOOKUP_CONFIG,
) -> tuple[list[str], list[str]]:
    suffixes = build_suffixes(episode_names, csv_records, config)
    teams = build_teams_from_episode_names(episode_names, suffixes, config)
    return teams, suffixes


# --- Parsing & catalog matching -----------------------------------------------


def _iter_split_candidates(core: str, teams: list[str]) -> list[tuple[str, str, bool, bool]]:
    """
    Yield (left, right, left_is_canonical, right_is_canonical) split candidates.

    Prefer splits anchored on known team tokens before naive underscore splits.
    """
    candidates: list[tuple[str, str, bool, bool]] = []
    seen: set[tuple[str, str]] = set()

    def add(left: str, right: str, left_known: bool, right_known: bool) -> None:
        key = (left, right)
        if not left or not right or key in seen:
            return
        seen.add(key)
        candidates.append((left, right, left_known, right_known))

    for team in sorted(teams, key=len, reverse=True):
        prefix = team + "_"
        if core.startswith(prefix):
            add(team, core[len(prefix):], True, False)
        suffix = "_" + team
        if core.endswith(suffix):
            add(core[: -len(suffix)], team, False, True)

    parts = core.split("_")
    for i in range(1, len(parts)):
        add("_".join(parts[:i]), "_".join(parts[i:]), False, False)

    return candidates


def _confidence_from_team_scores(score1: float, score2: float) -> float:
    """Average score with a penalty when one side is much weaker than the other."""
    avg = (score1 + score2) / 2
    weakest = min(score1, score2)
    return avg * 0.7 + weakest * 0.3


def parse_teams_from_core(
    core: str,
    teams: list[str],
    suffixes: list[str],
    min_score: float = 0.7,
) -> ParsedReplay | None:
    core = _normalize_core_tokens(core)
    core, suffix = _strip_suffix(core, suffixes)
    best: ParsedReplay | None = None

    for left, right, left_known, right_known in _iter_split_candidates(core, teams):
        if left_known and right_known:
            team1, team2 = left, right
            score1 = score2 = 100.0
        elif left_known:
            team1 = left
            score1 = 100.0
            matched, score2 = fuzzy_team(right, teams, min_score)
            team2 = matched
        elif right_known:
            team2 = right
            score2 = 100.0
            matched, score1 = fuzzy_team(left, teams, min_score)
            team1 = matched
        else:
            team1, score1 = fuzzy_team(left, teams, min_score)
            team2, score2 = fuzzy_team(right, teams, min_score)

        if not team1 or not team2 or team1 == team2:
            continue

        confidence = _confidence_from_team_scores(score1, score2)
        candidate = ParsedReplay(
            team1,
            team2,
            suffix,
            confidence,
            is_test=_is_test_token(left) or _is_test_token(right),
        )
        if best is None or candidate.confidence > best.confidence:
            best = candidate

    return best


def _parse_from_core_similarity(
    core: str,
    catalog: list[CatalogReplay],
    suffixes: list[str],
    config: LookupConfig,
) -> tuple[CatalogReplay | None, ParsedReplay | None]:
    """Fallback: match the whole core string against catalog episode cores."""
    best_item: CatalogReplay | None = None
    best_sim = 0.0
    for item in catalog:
        item_core = _episode_core(item.episode_name, suffixes, config)
        if not item_core:
            continue
        sim = _similarity(core, item_core)
        if sim > best_sim:
            best_sim = sim
            best_item = item

    if not best_item or best_sim < config.min_score:
        return None, None

    parsed = ParsedReplay(
        best_item.team1,
        best_item.team2,
        best_item.suffix,
        best_sim * 100,
        is_test=best_item.is_test,
    )
    return best_item, parsed


def parse_catalog_episode(
    episode_name: str,
    teams: list[str],
    suffixes: list[str],
    config: LookupConfig = DEFAULT_LOOKUP_CONFIG,
) -> CatalogReplay | None:
    basename = episode_name.split("/")[-1]
    if not basename.startswith(config.file_prefix):
        return None

    core = basename[len(config.file_prefix):]
    core, suffix = _strip_suffix(core, suffixes)
    parsed = parse_teams_from_core(core, teams, suffixes, min_score=config.min_score)
    if not parsed:
        return None

    return CatalogReplay(
        episode_name=episode_name,
        team1=parsed.team1,
        team2=parsed.team2,
        suffix=suffix,
        is_test=parsed.is_test,
    )


def parse_replay_key(
    key: str,
    teams: list[str],
    suffixes: list[str],
    config: LookupConfig = DEFAULT_LOOKUP_CONFIG,
) -> CatalogReplay | None:
    """Backward-compatible alias for parse_catalog_episode."""
    return parse_catalog_episode(key, teams, suffixes, config)


def build_catalog(
    episode_names: list[str],
    teams: list[str],
    suffixes: list[str],
    config: LookupConfig = DEFAULT_LOOKUP_CONFIG,
) -> list[CatalogReplay]:
    return [
        item
        for episode_name in episode_names
        if (item := parse_catalog_episode(episode_name, teams, suffixes, config))
    ]


def find_matches(
    catalog: list[CatalogReplay],
    parsed: ParsedReplay,
    *,
    allow_test: bool = False,
    input_core: str | None = None,
    suffixes: list[str] | None = None,
    config: LookupConfig = DEFAULT_LOOKUP_CONFIG,
) -> list[CatalogReplay]:
    candidates = [item for item in catalog if item.team_pair == parsed.team_pair]

    if not allow_test:
        non_test = [item for item in candidates if not item.is_test]
        if non_test:
            candidates = non_test

    if not candidates:
        return []

    if parsed.suffix is not None:
        with_suffix = [item for item in candidates if item.suffix == parsed.suffix]
        if with_suffix:
            candidates = with_suffix

    without_suffix = [item for item in candidates if item.suffix is None]
    if without_suffix:
        candidates = without_suffix

    if input_core and len(candidates) > 1 and suffixes is not None:
        candidates.sort(
            key=lambda item: _similarity(
                input_core,
                _episode_core(item.episode_name, suffixes, config) or "",
            ),
            reverse=True,
        )

    return candidates


def resolve_filename(
    input_name: str,
    episode_names: list[str],
    *,
    teams: list[str],
    suffixes: list[str],
    allow_test: bool = False,
    config: LookupConfig = DEFAULT_LOOKUP_CONFIG,
) -> tuple[CatalogReplay | None, ParsedReplay | None]:
    core = normalize_input(input_name, config)
    catalog = build_catalog(episode_names, teams, suffixes, config)

    parsed = parse_teams_from_core(core, teams, suffixes, min_score=config.min_score)
    if parsed:
        matches = find_matches(
            catalog,
            parsed,
            allow_test=allow_test,
            input_core=core,
            suffixes=suffixes,
            config=config,
        )
        if matches:
            return matches[0], parsed

    # Fallback when split/fuzzy team parsing fails or finds no catalog row.
    return _parse_from_core_similarity(core, catalog, suffixes, config)


# --- DSID resolution ----------------------------------------------------------


def _resolve_dsid_for_match(
    filename: str,
    csv_records: list[dict],
    *,
    parsed: ParsedReplay,
    catalog_match: CatalogReplay,
    teams: list[str],
    suffixes: list[str],
    config: LookupConfig,
) -> tuple[str, str]:
    """Map a catalog match to a DSID filename, preferring rows whose Audio appears in the filename."""
    extension = _filename_extension(filename)
    filename_lower = filename.lower()

    for rec in csv_records:
        episode = _csv_cell(rec, config.episode_column)
        if not episode.startswith(config.file_prefix):
            continue
        catalog_item = parse_catalog_episode(episode, teams, suffixes, config)
        if not catalog_item or catalog_item.team_pair != parsed.team_pair:
            continue
        audio = _csv_cell(rec, config.audio_column)
        dsid = _csv_cell(rec, config.dsid_column)
        if audio and dsid and audio.lower() in filename_lower:
            logger.info(
                "Fuzzy file rename lookup matched %s -> %s (audio=%s, confidence=%.1f%%)",
                filename,
                episode,
                audio,
                parsed.confidence,
            )
            return _format_dsid_filename(dsid, extension), episode

    for rec in csv_records:
        if _csv_cell(rec, config.episode_column) != catalog_match.episode_name:
            continue
        dsid = _csv_cell(rec, config.dsid_column)
        if dsid:
            logger.info(
                "Fuzzy file rename lookup matched %s -> %s (confidence=%.1f%%)",
                filename,
                catalog_match.episode_name,
                parsed.confidence,
            )
            return _format_dsid_filename(dsid, extension), catalog_match.episode_name

    return "", ""


def fuzzy_file_rename_lookup(
    filename: str,
    csv_records: list[dict],
    *,
    config: LookupConfig | None = None,
) -> FileRenameLookupResult:
    """Fuzzy-match a filename against CSV episode entries."""
    cfg = config or DEFAULT_LOOKUP_CONFIG

    episode_names = _episode_names_from_csv(csv_records, cfg)
    if not episode_names:
        logger.info("Fuzzy file rename lookup: no replay episode names in csv")
        return FileRenameLookupResult.no_match(filename)

    teams, suffixes = build_lookup_vocab(episode_names, csv_records, cfg)
    if not teams:
        logger.info("Fuzzy file rename lookup: no teams derived from csv episode names")
        return FileRenameLookupResult.no_match(filename)

    catalog_match, parsed = resolve_filename(
        filename,
        episode_names,
        teams=teams,
        suffixes=suffixes,
        allow_test=False,
        config=cfg,
    )
    if not catalog_match or not parsed:
        logger.info("Fuzzy file rename lookup: no match for filename: %s", filename)
        return FileRenameLookupResult.no_match(filename)

    new_filename, matched_episode = _resolve_dsid_for_match(
        filename,
        csv_records,
        parsed=parsed,
        catalog_match=catalog_match,
        teams=teams,
        suffixes=suffixes,
        config=cfg,
    )
    if not new_filename:
        return FileRenameLookupResult.no_match(filename)

    status = _classify_confidence(parsed, cfg, filename)
    if status == "no_match":
        return FileRenameLookupResult.no_match(filename)
    if status == "needs_review":
        return FileRenameLookupResult.needs_review(
            filename,
            new_filename,
            parsed.confidence,
            matched_episode,
        )
    return FileRenameLookupResult.auto(
        filename,
        new_filename,
        parsed.confidence,
        matched_episode,
    )


def load_csv_records(csv_path: str | Path) -> list[dict]:
    path = Path(csv_path)
    with path.open(encoding="utf-8-sig", newline="") as csv_file:
        return list(csv.DictReader(csv_file))


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    parser = argparse.ArgumentParser(
        description="Fuzzy-match a replay filename to a DSID using a CSV manifest.",
    )
    parser.add_argument("--csv", required=True, type=Path, help="Path to CSV manifest")
    parser.add_argument(
        "--filename",
        required=True,
        help="Input filename (typo-tolerant), e.g. WORLDCUP_Match_Replay_....mp4",
    )
    parser.add_argument(
        "--file-prefix",
        default=DEFAULT_FILE_PREFIX,
        help=f"Replay filename prefix (default: {DEFAULT_FILE_PREFIX!r})",
    )
    parser.add_argument(
        "--min-score",
        type=float,
        default=DEFAULT_LOOKUP_CONFIG.min_score,
        help="Fuzzy token cutoff 0–1 (default 0.7)",
    )
    parser.add_argument(
        "--min-confidence",
        type=float,
        default=DEFAULT_LOOKUP_CONFIG.min_confidence,
        help="Auto-rename confidence threshold 0–100 (default 70)",
    )
    parser.add_argument(
        "--min-review-confidence",
        type=float,
        default=DEFAULT_LOOKUP_CONFIG.min_review_confidence,
        help="Return needs_review suggestion when confidence is in [this, min-confidence) (default 50)",
    )
    args = parser.parse_args()

    cfg = LookupConfig(
        file_prefix=args.file_prefix,
        min_score=args.min_score,
        min_confidence=args.min_confidence,
        min_review_confidence=args.min_review_confidence,
    )

    csv_path = args.csv.expanduser().resolve()
    if not csv_path.is_file():
        logger.error("CSV file not found: %s", csv_path)
        return 1

    csv_records = load_csv_records(csv_path)
    logger.info("Loaded %s rows from %s", len(csv_records), csv_path)

    episode_names = _episode_names_from_csv(csv_records, cfg)
    teams, suffixes = build_lookup_vocab(episode_names, csv_records, cfg)
    logger.info("Derived %s teams and %s suffixes", len(teams), len(suffixes))

    result = fuzzy_file_rename_lookup(args.filename, csv_records, config=cfg)
    if result.status == "no_match":
        logger.error("No fuzzy match for filename: %s", args.filename)
        return 1

    logger.info(
        "Lookup %s: %s -> %s (confidence=%.1f%%, episode=%s)",
        result.status,
        args.filename,
        result.new_filename,
        result.confidence,
        result.matched_episode,
    )
    print(result.to_dict())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
