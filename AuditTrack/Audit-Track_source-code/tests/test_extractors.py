"""Tests for domain feature extractors."""
import numpy as np
import pytest
from audittrack.domain.extractors import DomainContextExtractor, TierAExtractor, TierBExtractor
from audittrack.core.schemas import Detection, Track
from audittrack.domain.schemas import FrameDomainContext


def make_detections(n=5, conf=0.8, spread=50):
    return [
        Detection(
            detection_idx=i,
            bbox=(float(i * spread), float(i * 30), float(i * spread + 40), float(i * 30 + 60)),
            confidence=conf,
        )
        for i in range(n)
    ]


def make_tracks(n=3, state="confirmed"):
    return [
        Track(
            track_id=i,
            state=state,
            bbox=(float(i * 50), float(i * 30), float(i * 50 + 40), float(i * 30 + 60)),
            velocity=(1.0, 0.5, 0.0, 0.0),
        )
        for i in range(n)
    ]


class TestTierAExtractor:
    def test_basic(self):
        extractor = TierAExtractor()
        dets = make_detections(5)
        tracks = make_tracks(3)
        feats = extractor.extract(frame_id=0, detections=dets, tracks=tracks)
        assert feats["detection_count"] == 5
        assert feats["track_count"] == 3   # confirmed tracks
        assert 0.0 <= feats["mean_detection_confidence"] <= 1.0
        assert feats["crowding_score"] >= 0.0

    def test_empty_detections(self):
        extractor = TierAExtractor()
        feats = extractor.extract(frame_id=0, detections=[], tracks=[])
        assert feats["detection_count"] == 0
        assert feats["mean_detection_confidence"] is None
        assert feats["crowding_score"] == 0.0

    def test_single_detection(self):
        extractor = TierAExtractor()
        dets = make_detections(1)
        feats = extractor.extract(frame_id=0, detections=dets, tracks=[])
        assert feats["crowding_score"] == 0.0   # no pairs to compare
        assert feats["iou_max"] == 0.0

    def test_relative_density_second_frame(self):
        """Relative density is computed from frame 2 onwards."""
        extractor = TierAExtractor()
        dets_5 = make_detections(5)
        dets_10 = make_detections(10)
        # Frame 1 — sets running mean
        feats1 = extractor.extract(frame_id=0, detections=dets_5, tracks=[])
        assert feats1["relative_detection_density"] is None  # first frame, no prior mean
        # Frame 2 — can now compute relative density
        feats2 = extractor.extract(frame_id=1, detections=dets_10, tracks=[])
        # 10 / 5.0 = 2.0
        assert feats2["relative_detection_density"] == pytest.approx(2.0, rel=0.1)

    def test_motion_from_velocity(self):
        extractor = TierAExtractor()
        tracks = make_tracks(3)
        feats = extractor.extract(frame_id=0, detections=[], tracks=tracks)
        # velocity = (1.0, 0.5, ...) -> speed = sqrt(1^2 + 0.5^2) ≈ 1.118
        assert feats["median_object_speed"] is not None
        assert feats["median_object_speed"] == pytest.approx(np.sqrt(1.0**2 + 0.5**2), rel=1e-3)

    def test_tentative_track_count(self):
        extractor = TierAExtractor()
        confirmed = make_tracks(2, state="confirmed")
        tentative = make_tracks(1, state="tentative")
        for i, t in enumerate(tentative):
            t.track_id = 100 + i
        tracks = confirmed + tentative
        feats = extractor.extract(frame_id=0, detections=[], tracks=tracks)
        assert feats["track_count"] == 2      # confirmed only
        assert feats["tentative_track_count"] == 1


class TestTierBExtractor:
    def test_bright_grayscale_image(self):
        extractor = TierBExtractor()
        img = np.ones((480, 640), dtype=np.uint8) * 200
        feats = extractor.extract(img)
        assert feats["brightness_mean"] == pytest.approx(200 / 255, rel=0.01)
        assert feats["night_proxy"] == pytest.approx(0.0, abs=0.1)

    def test_dark_grayscale_image(self):
        extractor = TierBExtractor()
        img = np.ones((480, 640), dtype=np.uint8) * 20
        feats = extractor.extract(img)
        assert feats["brightness_mean"] == pytest.approx(20 / 255, rel=0.01)
        # night_proxy should be high for dark image
        assert feats["night_proxy"] > 0.5

    def test_color_image(self):
        extractor = TierBExtractor()
        img = np.ones((480, 640, 3), dtype=np.uint8) * 128
        feats = extractor.extract(img)
        assert feats["brightness_mean"] is not None
        assert feats["sharpness_laplacian"] is not None
        assert feats["fog_haze_proxy"] is not None

    def test_sharpness_uniform_image(self):
        """A uniform image has Laplacian variance = 0."""
        extractor = TierBExtractor()
        img = np.full((100, 100), 128, dtype=np.uint8)
        feats = extractor.extract(img)
        assert feats["sharpness_laplacian"] == pytest.approx(0.0, abs=1e-6)

    def test_optical_flow_with_prev_frame(self):
        """Optical flow magnitude is None without prev_image, not None with it."""
        extractor = TierBExtractor()
        img = np.random.randint(0, 255, (100, 100), dtype=np.uint8)
        prev = np.random.randint(0, 255, (100, 100), dtype=np.uint8)
        feats_no_prev = extractor.extract(img)
        feats_with_prev = extractor.extract(img, prev_image=prev)
        assert feats_no_prev["global_optical_flow_magnitude"] is None
        assert feats_with_prev["global_optical_flow_magnitude"] is not None


class TestDomainContextExtractor:
    def test_extract_frame_tier_a_only(self):
        extractor = DomainContextExtractor()
        dets = make_detections(5)
        tracks = make_tracks(3)
        ctx = extractor.extract_frame(frame_id=0, detections=dets, tracks=tracks)
        assert isinstance(ctx, FrameDomainContext)
        assert ctx.detection_count == 5
        assert ctx.track_count == 3
        assert ctx.brightness_mean is None   # no image provided
        assert ctx.tier == "A"

    def test_extract_frame_with_image(self):
        extractor = DomainContextExtractor()
        dets = make_detections(3)
        img = np.ones((480, 640), dtype=np.uint8) * 100
        ctx = extractor.extract_frame(frame_id=0, detections=dets, tracks=[], image=img)
        assert ctx.brightness_mean is not None
        assert ctx.sharpness_laplacian is not None
        assert ctx.tier == "AB"

    def test_extract_frame_never_raises(self):
        """Should not raise even with empty inputs."""
        extractor = DomainContextExtractor()
        ctx = extractor.extract_frame(frame_id=0, detections=[], tracks=[], image=None)
        assert ctx is not None
        assert ctx.detection_count == 0

    def test_domain_context_attaches_to_trace(self):
        """Verify domain_context can be attached to DecisionTrace."""
        from audittrack.core.schemas import DecisionTrace
        ctx = FrameDomainContext(frame_id=0, detection_count=5)
        trace = DecisionTrace(frame_id=0, domain_context=ctx)
        assert trace.domain_context is ctx
        assert trace.domain_context.detection_count == 5

    def test_decision_trace_backward_compat(self):
        """DecisionTrace without domain_context must still work."""
        from audittrack.core.schemas import DecisionTrace
        trace = DecisionTrace(frame_id=0)
        assert trace.domain_context is None   # default

    def test_gt_occlusion_tier_c(self):
        """GT occlusion ratio computed when GT is provided."""
        extractor = DomainContextExtractor()
        gt = {
            "objects": [
                {"visibility": 0.1},  # occluded
                {"visibility": 0.8},  # visible
                {"visibility": 0.3},  # occluded (< 0.5)
            ]
        }
        ctx = extractor.extract_frame(frame_id=0, detections=[], tracks=[], gt=gt)
        # 2 of 3 objects have visibility < 0.5
        assert ctx.gt_occlusion_ratio == pytest.approx(2 / 3, rel=1e-3)
        assert "C" in ctx.tier

    def test_per_track_contexts(self):
        """Per-track contexts are populated from tracks."""
        extractor = DomainContextExtractor()
        tracks = make_tracks(3)
        tracks[0].time_since_update = 5
        ctx = extractor.extract_frame(frame_id=0, detections=[], tracks=tracks)
        assert len(ctx.track_local_contexts) == 3
        track_0_ctx = next(t for t in ctx.track_local_contexts if t.track_id == 0)
        assert track_0_ctx.occlusion_streak_duration == 5

    def test_pairwise_iou_subsampled_flag_not_set_for_small_n(self):
        """pairwise_iou_subsampled is False when n_det <= 200."""
        extractor = DomainContextExtractor()
        dets = make_detections(5)
        ctx = extractor.extract_frame(frame_id=0, detections=dets, tracks=[])
        assert ctx.pairwise_iou_subsampled is False


class TestPairwiseIoUSubsampling:
    """Tests for MAJOR-4 fix: pairwise IoU subsampling when n_det > 200."""

    def test_subsampling_flag_set_for_large_n(self):
        """pairwise_iou_subsampled is True when n_det > 200 (non-overlapping bboxes)."""
        extractor = DomainContextExtractor()
        # Create 250 non-overlapping detections by spacing them 100px apart
        large_dets = [
            Detection(
                detection_idx=i,
                bbox=(float(i * 100), 0.0, float(i * 100 + 40), 60.0),
                confidence=0.8,
            )
            for i in range(250)
        ]
        ctx = extractor.extract_frame(frame_id=0, detections=large_dets, tracks=[])
        # subsampling must have fired
        assert ctx.pairwise_iou_subsampled is True

    def test_subsampling_does_not_raise_or_return_none(self):
        """extract_frame with 250 detections does not raise and returns a valid context."""
        extractor = DomainContextExtractor()
        large_dets = [
            Detection(
                detection_idx=i,
                bbox=(float(i * 100), 0.0, float(i * 100 + 40), 60.0),
                confidence=0.7,
            )
            for i in range(250)
        ]
        ctx = extractor.extract_frame(frame_id=0, detections=large_dets, tracks=[])
        assert ctx is not None
        assert isinstance(ctx, FrameDomainContext)
        # crowding_score must be a float (not None), subsampled from 200 pairs
        assert ctx.crowding_score is not None
        assert isinstance(ctx.crowding_score, float)


class TestTrackLocalContextNeighborhood:
    """Tests for MAJOR-2 fix: local_neighborhood_density computation."""

    def test_overlapping_tracks_have_nonzero_neighborhood(self):
        """Two heavily overlapping tracks must both have local_neighbor_count > 0."""
        from audittrack.domain.extractors import TierAExtractor

        extractor = TierAExtractor()
        # Create two tracks with heavily overlapping bboxes
        t1 = Track(track_id=1, state="confirmed",
                   bbox=(100.0, 100.0, 200.0, 200.0), velocity=(1.0, 0.0, 0.0, 0.0))
        t2 = Track(track_id=2, state="confirmed",
                   bbox=(110.0, 110.0, 210.0, 210.0), velocity=(1.0, 0.0, 0.0, 0.0))
        contexts = extractor.extract_track_local_contexts([t1, t2], detections=[])

        assert len(contexts) == 2
        # Both tracks overlap each other; local_neighborhood_density must be non-None
        assert contexts[0].local_neighborhood_density is not None
        assert contexts[1].local_neighborhood_density is not None
        # Each should see exactly 1 neighbor (the other overlapping track)
        assert contexts[0].local_neighborhood_density >= 1
        assert contexts[1].local_neighborhood_density >= 1

    def test_non_overlapping_tracks_have_zero_neighborhood(self):
        """Tracks far apart have local_neighbor_count = 0."""
        from audittrack.domain.extractors import TierAExtractor

        extractor = TierAExtractor()
        t1 = Track(track_id=1, state="confirmed",
                   bbox=(0.0, 0.0, 50.0, 50.0), velocity=(0.0, 0.0, 0.0, 0.0))
        t2 = Track(track_id=2, state="confirmed",
                   bbox=(1000.0, 1000.0, 1050.0, 1050.0), velocity=(0.0, 0.0, 0.0, 0.0))
        contexts = extractor.extract_track_local_contexts([t1, t2], detections=[])

        assert contexts[0].local_neighborhood_density == 0
        assert contexts[1].local_neighborhood_density == 0

    def test_single_track_has_zero_neighborhood(self):
        """A single track has no neighbors."""
        from audittrack.domain.extractors import TierAExtractor

        extractor = TierAExtractor()
        t1 = Track(track_id=1, state="confirmed",
                   bbox=(100.0, 100.0, 200.0, 200.0), velocity=(0.0, 0.0, 0.0, 0.0))
        contexts = extractor.extract_track_local_contexts([t1], detections=[])

        assert len(contexts) == 1
        assert contexts[0].local_neighborhood_density == 0
