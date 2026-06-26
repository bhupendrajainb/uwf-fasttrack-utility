"""
Fuzzy-match World Cup replay filenames against CSV Asset Episode Name entries.

Handles typos and partial names by fuzzy-matching team tokens, e.g.:
  WORLDCUP_Match_Replay_Csta_de_Marfil_Ecador
    -> WORLDCUP_Match_Replay_Costa_de_Marfil_Ecuador
"""

from __future__ import annotations

import csv
import logging
import re
import sys
from dataclasses import dataclass
from pathlib import Path
from difflib import SequenceMatcher, get_close_matches

logger = logging.getLogger(__name__)

FILE_PREFIX = "WORLDCUP_Match_Replay_"


@dataclass
class ParsedReplay:
    team1: str
    team2: str
    suffix: str | None
    confidence: float
    is_test: bool = False


@dataclass
class S3Replay:
    key: str
    team1: str
    team2: str
    suffix: str | None
    is_test: bool


def normalize_input(name: str) -> str:
    name = name.strip()
    if name.startswith(FILE_PREFIX):
        name = name[len(FILE_PREFIX):]
    name = re.sub(r"\.[^.]+$", "", name)
    # strip trailing delivery id + locale, e.g. _5wrs62_es-MX
    match = re.match(
        r"^(?P<base>.+)_(?P<id>[a-zA-Z0-9]+)_(?P<locale>[a-z]{2}-[A-Z]{2})$",
        name,
        re.I,
    )
    if match:
        name = match.group("base")
    return name


def _similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def fuzzy_team(hint: str, teams: list[str], min_score: float = 0.7) -> tuple[str | None, float]:
    hint = hint.replace(" ", "_")
    matches = get_close_matches(hint, teams, n=1, cutoff=min_score)
    if matches:
        return matches[0], _similarity(hint, matches[0]) * 100

    best_team = max(teams, key=lambda team: _similarity(hint, team))
    best_score = _similarity(hint, best_team) * 100
    if best_score >= min_score * 100:
        return best_team, best_score

    hint_lower = hint.lower()
    for team in teams:
        if team.lower().endswith(hint_lower) or hint_lower.endswith(team.lower()):
            score = _similarity(hint, team) * 100
            if score >= min_score * 100:
                return team, score

    return None, best_score


def _strip_test(name: str) -> tuple[str, bool]:
    is_test = bool(re.search(r"test", name, re.I))
    clean = re.sub(r"test", "", name, flags=re.I).strip("_")
    return clean, is_test


def _strip_suffix(core: str, suffixes: list[str]) -> tuple[str, str | None]:
    for suffix in suffixes:
        token = f"_{suffix}"
        if core.endswith(token):
            return core[: -len(token)], suffix
    return core, None


def _episode_core(name: str, suffixes: list[str]) -> str | None:
    basename = name.split("/")[-1]
    if not basename.startswith(FILE_PREFIX):
        return None
    core = basename[len(FILE_PREFIX):]
    core, _ = _strip_suffix(core, suffixes)
    return core


def build_suffixes_from_csv(csv_records: list[dict]) -> list[str]:
    suffixes = {
        (rec.get("Audio") or "").strip()
        for rec in csv_records
        if (rec.get("Audio") or "").strip()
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
) -> list[str]:
    suffixes = set(build_suffixes_from_csv(csv_records or []))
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
) -> list[str]:
    cores = [
        core for name in episode_names
        if (core := _episode_core(name, suffixes))
    ]
    if not cores:
        return []

    simple_cores = [core for core in cores if core.count("_") == 1]
    complex_cores = sorted(
        [core for core in cores if core.count("_") != 1],
        key=len,
        reverse=True,
    )
    ordered_cores = simple_cores + complex_cores

    known_teams: set[str] = set()
    left_counts: dict[str, int] = {}
    right_counts: dict[str, int] = {}

    for core in ordered_cores:
        team1, team2 = split_core(core, known_teams, left_counts, right_counts)
        known_teams.add(team1)
        known_teams.add(team2)
        left_counts[team1] = left_counts.get(team1, 0) + 1
        right_counts[team2] = right_counts.get(team2, 0) + 1

    return sorted(known_teams)


def parse_teams_from_core(
    core: str,
    teams: list[str],
    suffixes: list[str],
    min_score: float = 0.7,
) -> ParsedReplay | None:
    core, suffix = _strip_suffix(core, suffixes)
    parts = core.split("_")
    best: ParsedReplay | None = None

    for i in range(1, len(parts)):
        hint1 = "_".join(parts[:i])
        hint2 = "_".join(parts[i:])

        team1, score1 = fuzzy_team(hint1, teams, min_score)
        team2, score2 = fuzzy_team(hint2, teams, min_score)
        if not team1 or not team2:
            continue

        test1 = bool(re.search(r"test", hint1, re.I))
        test2 = bool(re.search(r"test", hint2, re.I))
        confidence = (score1 + score2) / 2
        candidate = ParsedReplay(team1, team2, suffix, confidence, test1 or test2)

        if best is None or candidate.confidence > best.confidence:
            best = candidate

    return best


def parse_replay_key(
    key: str,
    teams: list[str],
    suffixes: list[str],
) -> S3Replay | None:
    basename = key.split("/")[-1]
    if not basename.startswith(FILE_PREFIX):
        return None

    core = basename[len(FILE_PREFIX):]
    core, suffix = _strip_suffix(core, suffixes)
    parsed = parse_teams_from_core(core, teams, suffixes)
    if not parsed:
        return None

    return S3Replay(
        key=key,
        team1=parsed.team1,
        team2=parsed.team2,
        suffix=suffix,
        is_test=parsed.is_test,
    )


def build_catalog(
    keys: list[str],
    teams: list[str],
    suffixes: list[str],
) -> list[S3Replay]:
    catalog: list[S3Replay] = []
    for key in keys:
        item = parse_replay_key(key, teams, suffixes)
        if item:
            catalog.append(item)
    return catalog


def find_matches(
    catalog: list[S3Replay],
    parsed: ParsedReplay,
    *,
    allow_test: bool = False,
) -> list[S3Replay]:
    team_pair = {parsed.team1, parsed.team2}

    candidates = [
        item for item in catalog
        if {item.team1, item.team2} == team_pair
    ]

    if not allow_test:
        non_test = [item for item in candidates if not item.is_test]
        if non_test:
            candidates = non_test

    if not candidates:
        return []

    if parsed.suffix is not None:
        with_suffix = [item for item in candidates if item.suffix == parsed.suffix]
        if with_suffix:
            return with_suffix

    base = [item for item in candidates if item.suffix is None]
    if base:
        return base

    return candidates


def build_lookup_vocab(
    episode_names: list[str],
    csv_records: list[dict] | None = None,
) -> tuple[list[str], list[str]]:
    suffixes = build_suffixes(episode_names, csv_records)
    teams = build_teams_from_episode_names(episode_names, suffixes)
    return teams, suffixes


def resolve_filename(
    input_name: str,
    keys: list[str],
    *,
    teams: list[str],
    suffixes: list[str],
    allow_test: bool = False,
    min_score: float = 0.7,
) -> tuple[S3Replay | None, ParsedReplay | None]:
    core = normalize_input(input_name)
    parsed = parse_teams_from_core(core, teams, suffixes, min_score=min_score)
    if not parsed:
        return None, None

    catalog = build_catalog(keys, teams, suffixes)
    matches = find_matches(
        catalog,
        parsed,
        allow_test=allow_test,
    )
    return (matches[0] if matches else None), parsed


def fuzzy_file_rename_lookup(
    filename: str,
    csv_records: list[dict],
    *,
    min_score: float = 0.7,
) -> tuple[bool, str]:
    """Fuzzy-match a filename against CSV Asset Episode Name entries."""
    episode_names = [
        (rec.get("Asset Episode Name") or "").strip()
        for rec in csv_records
        if (rec.get("Asset Episode Name") or "").strip().startswith(FILE_PREFIX)
    ]
    if not episode_names:
        logger.info("Fuzzy file rename lookup: no replay episode names in csv")
        return False, ""

    teams, suffixes = build_lookup_vocab(episode_names, csv_records)
    if not teams:
        logger.info("Fuzzy file rename lookup: no teams derived from csv episode names")
        return False, ""

    match, parsed = resolve_filename(
        filename,
        episode_names,
        teams=teams,
        suffixes=suffixes,
        allow_test=False,
        min_score=min_score,
    )
    if not match or not parsed:
        logger.info("Fuzzy file rename lookup: no match for filename: %s", filename)
        return False, ""

    matched_episode = match.key
    ext = filename.rsplit(".", 1)[-1] if filename and "." in filename else ""
    filename_lower = (filename or "").lower()

    file_found = False
    file_found_with_audio = False
    dsid = None
    dsid_with_audio = None
    for rec in csv_records:
        episode = (rec.get("Asset Episode Name") or "").strip()
        if episode != matched_episode:
            continue
        file_found = True
        dsid = (rec.get("DSID") or "").strip()
        audio = rec.get("Audio", "")
        if audio and audio.lower() in filename_lower:
            file_found_with_audio = True
            dsid_with_audio = (rec.get("DSID") or "").strip()

    if file_found_with_audio and dsid_with_audio:
        return True, f"{dsid_with_audio}.{ext}" if ext else dsid_with_audio
    if file_found and dsid:
        logger.info(
            "Fuzzy file rename lookup matched %s -> %s (confidence=%.1f%%)",
            filename,
            matched_episode,
            parsed.confidence,
        )
        return True, f"{dsid}.{ext}" if ext else dsid

    return False, ""


def load_csv_records(csv_path: str | Path) -> list[dict]:
    path = Path(csv_path)
    with path.open(encoding="utf-8-sig", newline="") as csv_file:
        return list(csv.DictReader(csv_file))


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")

    csv_path = Path("/Users/santhana/Downloads/file_rename_lookup.csv")
    filename = "WORLDCUP_Match_Replay_Csta_de_Marfil_Ecador.mp4"
    
    if not csv_path.is_file():
        logger.error("CSV file not found: %s", csv_path)
        return 1

    csv_records = load_csv_records(csv_path)
    logger.info("Loaded %s rows from %s", len(csv_records), csv_path)

    episode_names = [
        (rec.get("Asset Episode Name") or "").strip()
        for rec in csv_records
        if (rec.get("Asset Episode Name") or "").strip().startswith(FILE_PREFIX)
    ]
    teams, suffixes = build_lookup_vocab(episode_names, csv_records)
    logger.info("Derived %s teams and %s suffixes", len(teams), len(suffixes))

    found, new_filename = fuzzy_file_rename_lookup(filename, csv_records)
    if not found:
        logger.error("No fuzzy match for filename: %s", filename)
        return 1

    logger.info("Matched filename: %s -> %s", filename, new_filename)
    print(new_filename)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())