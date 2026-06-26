from pathlib import Path

import pytest

from shared.utils.file_fuzzy_lookup import (
    CatalogReplay,
    DEFAULT_LOOKUP_CONFIG,
    FileRenameLookupResult,
    LookupConfig,
    S3Replay,
    build_catalog,
    build_lookup_vocab,
    fuzzy_file_rename_lookup,
    fuzzy_team,
    load_csv_records,
    normalize_input,
    parse_catalog_episode,
    parse_teams_from_core,
    resolve_filename,
)

FIXTURE_CSV = Path(__file__).resolve().parent / "fixtures" / "file_rename_lookup.example.csv"


@pytest.fixture
def csv_records() -> list[dict]:
    return load_csv_records(FIXTURE_CSV)


def test_s3replay_alias_is_catalog_replay() -> None:
    assert S3Replay is CatalogReplay


def test_catalog_replay_key_property() -> None:
    item = CatalogReplay(
        episode_name="WORLDCUP_Match_Replay_A_B",
        team1="A",
        team2="B",
        suffix=None,
        is_test=False,
    )
    assert item.key == item.episode_name


def test_normalize_input_strips_prefix_and_extension() -> None:
    assert normalize_input("WORLDCUP_Match_Replay_Foo_Bar.mp4") == "Foo_Bar"


def test_normalize_input_strips_unicode_nbsp() -> None:
    nbsp = "\u00a0"
    raw = f"WORLDCUP_Match_Replay_Foo{nbsp}Bar.mp4"
    assert normalize_input(raw) == "Foo_Bar"


def test_fuzzy_team_typo() -> None:
    teams = ["Costa_de_Marfil", "Ecuador"]
    matched, score = fuzzy_team("Csta_de_Marfil", teams)
    assert matched == "Costa_de_Marfil"
    assert score >= 70


def test_parse_teams_from_core_typo_filename() -> None:
    teams = ["Costa_de_Marfil", "Ecuador"]
    core = normalize_input("WORLDCUP_Match_Replay_Csta_de_Marfil_Ecador.mp4")
    parsed = parse_teams_from_core(core, teams, suffixes=[])
    assert parsed is not None
    assert {parsed.team1, parsed.team2} == {"Costa_de_Marfil", "Ecuador"}


def test_parse_teams_anchors_on_known_team_prefix() -> None:
    teams = ["Costa_de_Marfil", "Ecuador"]
    parsed = parse_teams_from_core("Costa_de_Marfil_Ecuador", teams, suffixes=[])
    assert parsed is not None
    assert parsed.team1 == "Costa_de_Marfil"
    assert parsed.team2 == "Ecuador"
    assert parsed.confidence >= 95


def test_core_similarity_fallback_when_team_parse_fails() -> None:
    episode_names = ["WORLDCUP_Match_Replay_Costa_de_Marfil_Ecuador"]
    teams = ["Costa_de_Marfil", "Ecuador"]
    # Garbled enough that split+fuzzy team matching fails, but whole-string similarity still wins.
    match, parsed = resolve_filename(
        "WORLDCUP_Match_Replay_Crsta_de_Marfil_Ecudor.mp4",
        episode_names,
        teams=teams,
        suffixes=[],
        config=LookupConfig(min_score=0.72, min_confidence=70),
    )
    assert match is not None
    assert parsed is not None
    assert match.episode_name == episode_names[0]


def test_fuzzy_file_rename_lookup_docstring_example(csv_records: list[dict]) -> None:
    result = fuzzy_file_rename_lookup(
        "WORLDCUP_Match_Replay_Csta_de_Marfil_Ecador.mp4",
        csv_records,
    )
    assert result.status == "auto"
    assert result.rename_required is True
    assert result.new_filename == "550e8400-e29b-41d4-a716-446655440000.mp4"


def test_fuzzy_file_rename_lookup_prefers_audio_row(csv_records: list[dict]) -> None:
    result = fuzzy_file_rename_lookup(
        "WORLDCUP_Match_Replay_Csta_de_Marfil_Ecador_5wrs62_es-MX.mp4",
        csv_records,
    )
    assert result.status == "auto"
    assert result.new_filename == "660e8400-e29b-41d4-a716-446655440001.mp4"


def test_strict_confidence_returns_needs_review(csv_records: list[dict]) -> None:
    strict = LookupConfig(min_confidence=99.9)
    result = fuzzy_file_rename_lookup(
        "WORLDCUP_Match_Replay_Csta_de_Marfil_Ecador.mp4",
        csv_records,
        config=strict,
    )
    assert result.status == "needs_review"
    assert result.rename_required is False
    assert result.has_suggestion is True
    assert result.new_filename == "550e8400-e29b-41d4-a716-446655440000.mp4"
    assert result.confidence > 0
    assert "Costa_de_Marfil" in result.matched_episode


def test_below_review_threshold_returns_no_match(csv_records: list[dict]) -> None:
    strict = LookupConfig(min_confidence=99.9, min_review_confidence=99.9)
    result = fuzzy_file_rename_lookup(
        "WORLDCUP_Match_Replay_Csta_de_Marfil_Ecador.mp4",
        csv_records,
        config=strict,
    )
    assert result.status == "no_match"
    assert result.has_suggestion is False


def test_lookup_result_as_tuple() -> None:
    result = FileRenameLookupResult.needs_review(
        "old.mp4",
        "new.mp4",
        65.0,
        "WORLDCUP_Match_Replay_A_B",
    )
    rename_required, new_filename = result.as_tuple()
    assert rename_required is False
    assert new_filename == "new.mp4"


def test_custom_file_prefix() -> None:
    cfg = LookupConfig(file_prefix="ALEAGUE_Match_Replay_")
    assert normalize_input("ALEAGUE_Match_Replay_X_Y.mp4", cfg) == "X_Y"


def test_build_catalog_uses_episode_names(csv_records: list[dict]) -> None:
    episode_names = [
        (r.get("Asset Episode Name") or "").strip()
        for r in csv_records
        if (r.get("Asset Episode Name") or "").strip().startswith(DEFAULT_LOOKUP_CONFIG.file_prefix)
    ]
    teams, suffixes = build_lookup_vocab(episode_names, csv_records)
    catalog = build_catalog(episode_names, teams, suffixes)
    assert all(isinstance(c, CatalogReplay) for c in catalog)
    assert catalog[0].episode_name.startswith("WORLDCUP_Match_Replay_")


def test_parse_catalog_episode(csv_records: list[dict]) -> None:
    episode = "WORLDCUP_Match_Replay_Costa_de_Marfil_Ecuador"
    teams, suffixes = build_lookup_vocab([episode], csv_records)
    parsed = parse_catalog_episode(episode, teams, suffixes)
    assert parsed is not None
    assert {parsed.team1, parsed.team2} == {"Costa_de_Marfil", "Ecuador"}


def test_resolve_filename_returns_catalog_entry(csv_records: list[dict]) -> None:
    episode_names = [
        (r.get("Asset Episode Name") or "").strip()
        for r in csv_records
        if (r.get("Asset Episode Name") or "").strip().startswith(DEFAULT_LOOKUP_CONFIG.file_prefix)
    ]
    teams, suffixes = build_lookup_vocab(episode_names, csv_records)
    match, parsed = resolve_filename(
        "WORLDCUP_Match_Replay_Csta_de_Marfil_Ecador.mp4",
        episode_names,
        teams=teams,
        suffixes=suffixes,
    )
    assert match is not None
    assert parsed is not None
    assert match.episode_name == "WORLDCUP_Match_Replay_Costa_de_Marfil_Ecuador"
