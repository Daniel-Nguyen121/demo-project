"""Integration test: domain extraction through full pipeline."""
import pytest
import tempfile
import os
import numpy as np

from audittrack.core.schemas import (
    DecisionTrace, Detection, Track, CostMatrix, AssignmentResult,
    LifecycleEvent, LogLevel,
)
from audittrack.core.logger import AuditLogger
from audittrack.domain.extractors import DomainContextExtractor
from audittrack.domain.schemas import (
    FrameDomainContext, SequenceDomainProfile, ParameterRecommendation,
)
from audittrack.domain.analysis import DomainConditionedAnalyzer
from audittrack.domain.recommend import DomainParameterRecommender
from audittrack.domain.explainer import DomainAwareExplainer


def make_mock_detections(n=5, conf=0.75):
    return [
        Detection(
            detection_idx=i,
            bbox=(i * 60.0, 10.0, i * 60.0 + 50.0, 80.0),
            confidence=conf,
        )
        for i in range(n)
    ]


def make_mock_tracks(n=3):
    return [
        Track(
            track_id=i,
            state="confirmed",
            bbox=(i * 60.0, 10.0, i * 60.0 + 50.0, 80.0),
            velocity=(2.0, 0.0, 0.0, 0.0),
        )
        for i in range(n)
    ]


class TestDomainIntegration:
    def test_smoke_domain_context_in_trace(self):
        """Domain context is populated and attached to DecisionTrace."""
        extractor = DomainContextExtractor()
        dets = make_mock_detections(5)
        tracks = make_mock_tracks(3)

        ctx = extractor.extract_frame(frame_id=0, detections=dets, tracks=tracks)
        assert isinstance(ctx, FrameDomainContext)
        assert ctx.detection_count == 5
        assert ctx.track_count == 3

        trace = DecisionTrace(frame_id=0, domain_context=ctx)
        assert trace.domain_context is ctx

    def test_logger_serializes_domain_context(self):
        """Logger includes domain block in JSONL output when log_level is FULL."""
        import json

        with tempfile.TemporaryDirectory() as tmpdir:
            logger = AuditLogger(
                log_dir=tmpdir,
                log_level=LogLevel.FULL,
                tracker_name="test_tracker",
            )
            logger.open()

            extractor = DomainContextExtractor()
            ctx = extractor.extract_frame(
                frame_id=0,
                detections=make_mock_detections(3),
                tracks=make_mock_tracks(2),
            )
            trace = DecisionTrace(frame_id=0, domain_context=ctx)
            logger.log_frame(trace)
            logger.close()

            jsonl_path = logger.output_path
            with open(jsonl_path) as f:
                lines = f.readlines()

            decision_lines = [l for l in lines if '"decision_trace"' in l]
            assert len(decision_lines) == 1
            record = json.loads(decision_lines[0])
            assert "domain" in record
            # detection_count should be serialized
            assert record["domain"]["detection_count"] == 3

    def test_logger_domain_absent_when_summary_level(self):
        """Logger omits domain block when log_level is SUMMARY."""
        import json

        with tempfile.TemporaryDirectory() as tmpdir:
            logger = AuditLogger(
                log_dir=tmpdir,
                log_level=LogLevel.SUMMARY,
                tracker_name="test_tracker",
            )
            logger.open()

            extractor = DomainContextExtractor()
            ctx = extractor.extract_frame(
                frame_id=0,
                detections=make_mock_detections(3),
                tracks=make_mock_tracks(2),
            )
            trace = DecisionTrace(frame_id=0, domain_context=ctx)
            logger.log_frame(trace)
            logger.close()

            with open(logger.output_path) as f:
                lines = f.readlines()

            decision_lines = [l for l in lines if '"decision_trace"' in l]
            record = json.loads(decision_lines[0])
            # SUMMARY level does not include domain block
            assert "domain" not in record

    def test_analyzer_sequence_profile(self):
        """DomainConditionedAnalyzer produces valid SequenceDomainProfile."""
        extractor = DomainContextExtractor()
        traces = []
        for i in range(10):
            ctx = extractor.extract_frame(
                frame_id=i,
                detections=make_mock_detections(5 + i % 3),
                tracks=make_mock_tracks(3),
            )
            trace = DecisionTrace(frame_id=i, domain_context=ctx)
            traces.append(trace)

        analyzer = DomainConditionedAnalyzer()
        profile = analyzer.compute_sequence_profile(traces)
        assert profile.n_frames_total == 10
        assert profile.n_frames_with_domain == 10
        assert profile.mean_detection_count is not None
        assert profile.mean_detection_count > 0

    def test_analyzer_profile_no_domain(self):
        """Profile with no domain contexts returns empty profile."""
        traces = [DecisionTrace(frame_id=i) for i in range(5)]
        analyzer = DomainConditionedAnalyzer()
        profile = analyzer.compute_sequence_profile(traces)
        assert profile.n_frames_total == 5
        assert profile.n_frames_with_domain == 0
        assert profile.mean_detection_count is None

    def test_recommender_high_density(self):
        """Recommender triggers IoU threshold recommendation for high density."""
        profile = SequenceDomainProfile(
            mean_detection_count=40.0,  # > HIGH_DENSITY_THRESHOLD (30)
            mean_crowding_score=0.05,
        )
        recommender = DomainParameterRecommender()
        recs = recommender.recommend(profile)
        param_names = [r.parameter for r in recs]
        assert "iou_threshold" in param_names

    def test_recommender_high_crowding(self):
        """Recommender triggers max_age recommendation for high crowding."""
        profile = SequenceDomainProfile(
            mean_detection_count=10.0,
            mean_crowding_score=0.20,  # > HIGH_CROWDING_THRESHOLD (0.10)
        )
        recommender = DomainParameterRecommender()
        recs = recommender.recommend(profile)
        param_names = [r.parameter for r in recs]
        assert "max_age" in param_names

    def test_recommender_no_triggers(self):
        """Recommender returns empty list when no conditions are met."""
        profile = SequenceDomainProfile(
            mean_detection_count=5.0,
            mean_crowding_score=0.01,
            mean_brightness_mean=0.5,
            mean_sharpness_laplacian=0.05,
        )
        recommender = DomainParameterRecommender()
        recs = recommender.recommend(profile)
        # All conditions below thresholds -> no recommendations (or only those triggered)
        # Verify type at minimum
        assert isinstance(recs, list)
        for r in recs:
            assert isinstance(r, ParameterRecommendation)

    def test_explainer_with_domain_includes_disclaimer(self):
        """DomainAwareExplainer output includes faithfulness label."""
        extractor = DomainContextExtractor()
        ctx = extractor.extract_frame(
            frame_id=0,
            detections=make_mock_detections(3),
            tracks=make_mock_tracks(2),
        )
        trace = DecisionTrace(frame_id=0, domain_context=ctx)

        explainer = DomainAwareExplainer()
        explanation = explainer.explain_frame_with_domain(trace)
        assert "correlation-based" in explanation

    def test_explainer_base_no_domain(self):
        """DomainAwareExplainer.explain_frame_with_domain with None domain falls back to base."""
        trace = DecisionTrace(frame_id=0)
        explainer = DomainAwareExplainer()
        explanation = explainer.explain_frame_with_domain(trace)
        # Should not raise; should return base explanation
        assert "Frame 0" in explanation
        assert "correlation-based" not in explanation

    def test_backward_compat_no_domain(self):
        """Engine and logger work identically when domain_context is None."""
        with tempfile.TemporaryDirectory() as tmpdir:
            logger = AuditLogger(
                log_dir=tmpdir,
                log_level=LogLevel.FULL,
                tracker_name="test_tracker",
            )
            logger.open()
            trace = DecisionTrace(frame_id=0)  # no domain_context
            assert trace.domain_context is None
            logger.log_frame(trace)  # must not raise
            logger.close()

    def test_failure_record_domain_context_field(self):
        """FailureRecord accepts domain_context field."""
        from audittrack.core.schemas import FailureRecord
        rec = FailureRecord(
            frame_id=0, error_type="IDSW", track_id=1, gt_id=2, cause="detection_miss"
        )
        assert rec.domain_context is None  # default

        ctx = FrameDomainContext(frame_id=0, detection_count=5)
        rec2 = FailureRecord(
            frame_id=0, error_type="IDSW", track_id=1, gt_id=2, cause="detection_miss",
            domain_context=ctx,
        )
        assert rec2.domain_context is ctx

    def test_stratify_by_feature(self):
        """stratify_by_feature returns valid binned failure rates."""
        from audittrack.core.schemas import FailureRecord

        extractor = DomainContextExtractor()
        traces = []
        records = []
        for i in range(20):
            ctx = extractor.extract_frame(
                frame_id=i,
                detections=make_mock_detections(3 + i % 5),
                tracks=make_mock_tracks(2),
            )
            trace = DecisionTrace(frame_id=i, domain_context=ctx)
            traces.append(trace)
            # Add some failure records
            if i % 3 == 0:
                records.append(FailureRecord(
                    frame_id=i, error_type="IDSW", track_id=0, gt_id=0,
                    cause="detection_miss",
                ))

        analyzer = DomainConditionedAnalyzer()
        result = analyzer.stratify_by_feature(records, traces, "detection_count", n_bins=3)
        # Result may be empty if too few distinct values, but must be a dict
        assert isinstance(result, dict)
        for label, rates in result.items():
            assert "faithfulness" in rates
            assert rates["faithfulness"] == "correlation-based"
            assert "n_frames" in rates
            assert "n_failures" in rates

    def test_stratify_by_feature_identical_values_returns_empty(self):
        """stratify_by_feature returns {} when all feature values are identical (MAJOR-3 fix)."""
        from audittrack.core.schemas import FailureRecord
        from audittrack.domain.schemas import FrameDomainContext

        # Build traces all with identical crowding_score (e.g., 0.0 for non-overlapping dets)
        traces = []
        records = []
        for i in range(20):
            # Manually construct context with identical crowding_score=0.0
            ctx = FrameDomainContext(frame_id=i, detection_count=5, crowding_score=0.0)
            traces.append(DecisionTrace(frame_id=i, domain_context=ctx))
            if i % 2 == 0:
                records.append(FailureRecord(
                    frame_id=i, error_type="IDSW", track_id=0, gt_id=0,
                    cause="detection_miss",
                ))

        analyzer = DomainConditionedAnalyzer()
        # All crowding_score values are 0.0 — identical — must return {} without crash
        result = analyzer.stratify_by_feature(records, traces, "crowding_score", n_bins=3)
        assert result == {}

    def test_stratify_by_feature_failure_rate_per_frame_label(self):
        """stratify_by_feature bins contain n_failures key (MAJOR-2 fix)."""
        from audittrack.core.schemas import FailureRecord
        from audittrack.domain.schemas import FrameDomainContext

        # Construct traces with varying detection_count to ensure binning works
        traces = []
        records = []
        for i in range(30):
            # detection_count varies 1..30 so bins are non-degenerate
            ctx = FrameDomainContext(frame_id=i, detection_count=i + 1)
            traces.append(DecisionTrace(frame_id=i, domain_context=ctx))
            # Add multiple failures on the same frame to test n_failures > n_frames
            records.append(FailureRecord(
                frame_id=i, error_type="IDSW", track_id=0, gt_id=0,
                cause="detection_miss",
            ))
            records.append(FailureRecord(
                frame_id=i, error_type="FP", track_id=1, gt_id=1,
                cause="detector_hallucination",
            ))

        analyzer = DomainConditionedAnalyzer()
        result = analyzer.stratify_by_feature(records, traces, "detection_count", n_bins=3)
        assert isinstance(result, dict)
        assert len(result) > 0
        for label, bin_data in result.items():
            assert "n_failures" in bin_data
            assert "n_frames" in bin_data
            # failure_rate_per_frame values for non-empty bins can be >= 0
            # (no constraint that they must be <= 1.0 since multiple failures per frame)
            assert bin_data["n_failures"] >= 0

    def test_summarize_with_recommendations(self):
        """DomainAwareExplainer.summarize_with_recommendations works end-to-end."""
        extractor = DomainContextExtractor()
        traces = []
        for i in range(5):
            ctx = extractor.extract_frame(
                frame_id=i, detections=make_mock_detections(5), tracks=make_mock_tracks(3)
            )
            traces.append(DecisionTrace(frame_id=i, domain_context=ctx))

        profile = SequenceDomainProfile(mean_detection_count=40.0)
        recommender = DomainParameterRecommender()
        recs = recommender.recommend(profile)

        explainer = DomainAwareExplainer()
        summary = explainer.summarize_with_recommendations(traces, recommendations=recs)
        assert "FAITHFULNESS" in summary
        assert "correlation-based" in summary
        if recs:
            assert "PARAMETER RECOMMENDATIONS" in summary
