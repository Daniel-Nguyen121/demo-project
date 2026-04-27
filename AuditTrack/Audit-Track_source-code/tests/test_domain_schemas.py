"""Tests for domain schema dataclasses."""
import pytest
from audittrack.domain.schemas import (
    FrameDomainContext,
    TrackLocalContext,
    SequenceDomainProfile,
    DomainMetadata,
    ParameterRecommendation,
    WeatherLabel,
    TimeOfDay,
    SceneType,
    ObservabilityTier,
)


def test_frame_domain_context_defaults():
    ctx = FrameDomainContext()
    assert ctx.frame_id == 0
    assert ctx.tier is None
    assert ctx.detection_count is None
    assert ctx.brightness_mean is None
    assert ctx.gt_occlusion_ratio is None
    assert ctx.metadata is None
    assert ctx.track_local_contexts == []


def test_frame_domain_context_partial():
    ctx = FrameDomainContext(
        frame_id=5,
        detection_count=10,
        mean_detection_confidence=0.8,
        tier="A",
    )
    assert ctx.frame_id == 5
    assert ctx.detection_count == 10
    assert ctx.mean_detection_confidence == 0.8
    assert ctx.tier == "A"
    assert ctx.brightness_mean is None  # Tier B, not set


def test_domain_metadata_defaults():
    meta = DomainMetadata()
    assert meta.weather_label is None  # defaults to None (unknown)
    assert meta.time_of_day is None
    assert meta.scene_type is None
    assert meta.fps is None
    assert meta.image_width is None


def test_domain_metadata_with_values():
    meta = DomainMetadata(
        image_width=1280,
        image_height=720,
        fps=25.0,
        scene_type=SceneType.OUTDOOR_STATIC,
        weather_label=WeatherLabel.CLEAR,
        time_of_day=TimeOfDay.DAY,
        dataset_name="MOT17",
        sequence_name="MOT17-02-DPM",
    )
    assert meta.image_width == 1280
    assert meta.scene_type == SceneType.OUTDOOR_STATIC
    assert meta.weather_label == WeatherLabel.CLEAR
    assert meta.dataset_name == "MOT17"


def test_sequence_domain_profile_defaults():
    profile = SequenceDomainProfile()
    assert profile.n_frames_total is None
    assert profile.mean_brightness_mean is None
    assert profile.failure_rates is None
    assert profile.dominant_failure_cause is None


def test_parameter_recommendation_defaults():
    rec = ParameterRecommendation()
    assert rec.parameter == ""
    assert rec.current_value is None
    assert rec.suggested_value is None
    assert rec.evidence_level == "HEURISTIC"
    assert rec.confidence == 0.0


def test_parameter_recommendation_with_values():
    rec = ParameterRecommendation(
        parameter="max_age",
        suggested_value=5,
        evidence_level="THEORETICALLY_GROUNDED",
        confidence=0.75,
        risk="May increase fragmentation.",
        theory_reference="DOMAIN_AWARE_THEORY.md Section 4, Rule 2",
    )
    assert rec.parameter == "max_age"
    assert rec.suggested_value == 5
    assert rec.evidence_level == "THEORETICALLY_GROUNDED"
    assert rec.confidence == pytest.approx(0.75)


def test_track_local_context_defaults():
    tlc = TrackLocalContext()
    assert tlc.track_id == 0
    assert tlc.local_neighborhood_density is None
    assert tlc.occlusion_streak_duration is None
    assert tlc.visibility_proxy is None
    assert tlc.motion_unpredictability is None
    assert tlc.kalman_innovation_norm is None
    assert tlc.mahalanobis_distance is None


def test_observability_tier_enum():
    assert ObservabilityTier.A.value == "A"
    assert ObservabilityTier.B.value == "B"
    assert ObservabilityTier.C.value == "C"


def test_weather_label_enum():
    assert WeatherLabel.CLEAR.value == "clear"
    assert WeatherLabel.FOG.value == "fog"
    assert WeatherLabel.UNKNOWN.value == "unknown"


def test_scene_type_enum():
    assert SceneType.INDOOR.value == "indoor"
    assert SceneType.OUTDOOR_STATIC.value == "outdoor_static"
    assert SceneType.OUTDOOR_MOVING_CAMERA.value == "outdoor_moving"


def test_time_of_day_enum():
    assert TimeOfDay.DAY.value == "day"
    assert TimeOfDay.NIGHT.value == "night"
    assert TimeOfDay.DUSK_DAWN.value == "dusk_dawn"
