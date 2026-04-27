"""
Domain-conditioned parameter recommendations.

All recommendations are hypothesis-based, not guaranteed optimal.
Evidence levels: THEORETICALLY_GROUNDED | EMPIRICALLY_SUPPORTED | HEURISTIC

Reference: DOMAIN_AWARE_THEORY.md Section 4 (parameter recommendation rules).
"""

from __future__ import annotations

from typing import List, Optional

from .schemas import SequenceDomainProfile, ParameterRecommendation


class DomainParameterRecommender:
    """
    Generate evidence-labeled parameter adjustment recommendations
    based on observed sequence domain profile.

    Recommendations are conservative and hypothesis-based.
    They do NOT guarantee performance improvement.
    """

    # Density thresholds
    HIGH_DENSITY_THRESHOLD: int = 30          # detections per frame (rho)
    HIGH_CROWDING_THRESHOLD: float = 0.10     # crowding_score; Theory 1.2.1

    # Illumination thresholds
    DARK_BRIGHTNESS_THRESHOLD: float = 0.20   # mean brightness (normalized [0,1])
    LOW_SHARPNESS_THRESHOLD: float = 0.002    # Laplacian variance (normalized image)
    HIGH_FOG_THRESHOLD: float = 0.5           # fog_haze_proxy score

    # Motion thresholds
    HIGH_SPEED_THRESHOLD: float = 15.0        # px/frame
    HIGH_STD_SPEED_THRESHOLD: float = 8.0     # std of median_object_speed

    # Detection quality
    HIGH_LOW_CONF_RATIO: float = 0.20         # low_confidence_ratio trigger (ByteTrack rule)

    # Camera motion threshold
    HIGH_FLOW_THRESHOLD: float = 5.0          # global_optical_flow_magnitude px/frame

    def recommend(
        self,
        profile: SequenceDomainProfile,
        tracker_name: str = "",
    ) -> List[ParameterRecommendation]:
        """
        Generate recommendations based on the sequence domain profile.

        Parameters
        ----------
        profile : SequenceDomainProfile
        tracker_name : str
            Used to filter tracker-specific recommendations.

        Returns
        -------
        List[ParameterRecommendation]
            May be empty if no trigger conditions are met.
        """
        recs: List[ParameterRecommendation] = []

        # ------------------------------------------------------------------ #
        # Rule 1: High density → loosen IoU threshold (DECREASE)              #
        # Theory: DOMAIN_AWARE_THEORY.md Section 4, Rule 1                    #
        # In crowded scenes the correct pair's IoU shrinks as objects crowd    #
        # each other; lowering the gate (decreasing tau_match) ensures the    #
        # correct pair still passes the threshold.                             #
        # ------------------------------------------------------------------ #
        # NOTE (MAJOR-1 R2): mean_detection_count is used as a proxy for crowding
        # per-frame density. The policy spec specifies mean_crowding_score > 0.10 as
        # the theoretically preferred trigger (Sub-condition 1A) because crowding_score
        # captures actual pairwise overlap. Detection count is only a proxy: a scene
        # with 35 well-separated detections (crowding_score ≈ 0) will trigger this rule
        # even though the policy's crowding trigger would not fire. Both are valid
        # triggers with different sensitivity/specificity tradeoffs. crowding_score
        # requires pairwise IoU computation which may be subsampled for large N.
        # Policy Sub-condition 1B (mean_bbox_side_length-based motion trigger) is not
        # implemented because mean_bbox_side_length is not aggregated in the current
        # compute_sequence_profile() implementation.
        if (profile.mean_detection_count is not None and
                profile.mean_detection_count > self.HIGH_DENSITY_THRESHOLD):
            recs.append(ParameterRecommendation(
                parameter="iou_threshold",
                suggested_value="decrease by 0.05-0.10 (loosen the gate)",
                trigger_condition=(
                    f"mean_detection_count={profile.mean_detection_count:.1f} "
                    f"> {self.HIGH_DENSITY_THRESHOLD} is used as a proxy for crowding "
                    f"per-frame density (detection count proxy; policy spec specifies "
                    f"mean_crowding_score > 0.10 as theoretically preferred trigger, "
                    f"but crowding_score requires pairwise IoU computation which may "
                    f"be subsampled for large N — both are valid triggers). "
                    f"Suggests elevated crowding and threshold_mismatch risk "
                    f"(correlation-based)"
                ),
                evidence_level="THEORETICALLY_GROUNDED",
                confidence=0.70,
                risk=(
                    "Lowering tau_match reduces threshold_mismatch failures "
                    "(correct pairs pass the gate) but increases IDSW because "
                    "wrong pairs with moderate IoU also pass. Backfire occurs "
                    "when crowding_score > 0.30: do not apply in that regime. "
                    "Magnitude of -0.10 is a heuristic. "
                    "Validate empirically per dataset before applying."
                ),
                theory_reference="DOMAIN_AWARE_THEORY.md Section 4, Rule 1",
            ))

        # ------------------------------------------------------------------ #
        # Rule 2: High crowding → reduce max_age (avoid ghost tracks)         #
        # Theory: DOMAIN_AWARE_THEORY.md Section 4, Rule 2                    #
        # ------------------------------------------------------------------ #
        if (profile.mean_crowding_score is not None and
                profile.mean_crowding_score > self.HIGH_CROWDING_THRESHOLD):
            recs.append(ParameterRecommendation(
                parameter="max_age",
                suggested_value="decrease by 1-3 frames",
                trigger_condition=(
                    f"mean_crowding_score={profile.mean_crowding_score:.3f} "
                    f"> {self.HIGH_CROWDING_THRESHOLD} may indicate elevated ghost "
                    f"track risk in rapidly changing scenes (correlation-based)"
                ),
                evidence_level="HEURISTIC",
                confidence=0.55,
                risk=(
                    "Shorter max_age increases fragmentation; "
                    "tracks will die faster during occlusion. "
                    "Do not apply if bbox_overlap_rate > 0.30 (real occlusions likely). "
                    "Validate empirically per dataset before applying."
                ),
                theory_reference="DOMAIN_AWARE_THEORY.md Section 4, Rule 2",
            ))

        # ------------------------------------------------------------------ #
        # Rule 3: Low brightness → reduce confidence threshold                #
        # Theory: DOMAIN_AWARE_THEORY.md Section 4, Rule 3                    #
        # Note (MAJOR-1): policy spec Rule 2 also requires mean_detection_    #
        # confidence < 0.50 for a stronger conjunctive trigger; this          #
        # implementation fires on brightness alone (single-condition).        #
        # Marked HEURISTIC for the brightness-only variant (single-condition   #
        # trigger; policy spec requires conjunctive confidence check too).    #
        # ------------------------------------------------------------------ #
        if (profile.mean_brightness_mean is not None and
                profile.mean_brightness_mean < self.DARK_BRIGHTNESS_THRESHOLD):
            recs.append(ParameterRecommendation(
                parameter="confidence_threshold",
                suggested_value="decrease by 0.05-0.10",
                trigger_condition=(
                    f"mean_brightness_mean={profile.mean_brightness_mean:.3f} "
                    f"< {self.DARK_BRIGHTNESS_THRESHOLD} suggests nighttime or dark "
                    f"scene conditions that may correlate with detector confidence "
                    f"degradation (correlation-based; Tier B feature)"
                ),
                evidence_level="HEURISTIC",
                confidence=0.65,
                risk=(
                    "Lower threshold admits more false positives; "
                    "monitor FP rate carefully. "
                    "Especially dangerous in high-clutter scenes. "
                    "Do not apply if bbox_overlap_rate > 0.40 or if "
                    "two-stage matching is already active. "
                    "Validate empirically per dataset before applying."
                ),
                theory_reference="DOMAIN_AWARE_THEORY.md Section 4, Rule 3",
            ))

        # ------------------------------------------------------------------ #
        # Rule 4: Low sharpness (blur) → reduce appearance weight             #
        # Theory: DOMAIN_AWARE_THEORY.md Section 4, Rule 4                    #
        # Note (MAJOR-1): policy spec Rule 3 specifies three sub-conditions   #
        # (3A brightness, 3B sharpness, 3C discriminability); this            #
        # implementation uses sharpness alone (sub-condition 3B only).        #
        # Retained as implementation extension; marked accordingly.           #
        # ------------------------------------------------------------------ #
        if (profile.mean_sharpness_laplacian is not None and
                profile.mean_sharpness_laplacian < self.LOW_SHARPNESS_THRESHOLD):
            appearance_trackers = ["DeepSORT", "BoT-SORT", "StrongSORT", "Deep OC-SORT"]
            recs.append(ParameterRecommendation(
                parameter="appearance_weight",
                suggested_value="decrease toward 0.0 (rely on IoU only)",
                trigger_condition=(
                    f"mean_sharpness_laplacian={profile.mean_sharpness_laplacian:.4f} "
                    f"< {self.LOW_SHARPNESS_THRESHOLD} suggests severe blur that may "
                    f"reduce appearance feature discriminability (correlation-based; "
                    f"Tier B feature)"
                ),
                evidence_level="THEORETICALLY_GROUNDED",
                confidence=0.72,
                risk=(
                    "Without appearance, tracker falls back to IoU-only; "
                    "suitable for short occlusions only. "
                    "Applicable only to appearance-capable trackers "
                    "(DeepSORT, BoT-SORT, StrongSORT, Deep OC-SORT). "
                    "Backfire in dense scenes (crowding_score > 0.20): "
                    "appearance needed to disambiguate nearby objects. "
                    "Validate empirically per dataset before applying."
                ),
                theory_reference="DOMAIN_AWARE_THEORY.md Section 4, Rule 4",
            ))

        # ------------------------------------------------------------------ #
        # Rule 5: High motion unpredictability → widen Mahalanobis gate       #
        # Theory: DOMAIN_AWARE_THEORY.md Section 4, Rule 5                    #
        # NOTE: This rule is an implementation EXTENSION not present in the   #
        # 6-rule policy spec (PARAMETER_RECOMMENDATION_POLICY.md). It is     #
        # retained as a heuristic extension based on KF theory (high speed    #
        # variance -> KF constant-velocity model degrades -> gate needs        #
        # widening). evidence_level set to HEURISTIC per policy MAJOR-1 fix.  #
        # ------------------------------------------------------------------ #
        if (profile.std_median_object_speed is not None and
                profile.std_median_object_speed > self.HIGH_STD_SPEED_THRESHOLD):
            recs.append(ParameterRecommendation(
                parameter="mahalanobis_gate",
                suggested_value="increase chi2 threshold by 20-50%",
                trigger_condition=(
                    f"std_median_object_speed={profile.std_median_object_speed:.1f} "
                    f"> {self.HIGH_STD_SPEED_THRESHOLD} px/frame suggests high motion "
                    f"unpredictability that may correlate with KF gate failures "
                    f"(correlation-based; implementation extension beyond policy spec)"
                ),
                evidence_level="HEURISTIC",
                confidence=0.68,
                risk=(
                    "Wider gate may allow incorrect associations "
                    "across longer distances in crowded scenes. "
                    "This rule is an implementation extension not in the policy spec. "
                    "Validate empirically per dataset before applying."
                ),
                theory_reference="DOMAIN_AWARE_THEORY.md Section 4, Rule 5",
            ))

        # ------------------------------------------------------------------ #
        # Rule 6: High fog proxy → disable CMC                                #
        # Theory: DOMAIN_AWARE_THEORY.md Section 4, Rule 6                    #
        # NOTE: This rule is an implementation EXTENSION not in the policy    #
        # spec as a standalone rule (policy spec Rule 5 covers CMC enable;    #
        # no disable direction exists in the policy spec). Retained as a      #
        # heuristic extension. evidence_level = HEURISTIC.                    #
        # ------------------------------------------------------------------ #
        if (profile.mean_fog_haze_proxy is not None and
                profile.mean_fog_haze_proxy > self.HIGH_FOG_THRESHOLD):
            cmc_trackers = ["BoT-SORT", "StrongSORT"]
            recs.append(ParameterRecommendation(
                parameter="cmc_activation",
                suggested_value=False,
                trigger_condition=(
                    f"mean_fog_haze_proxy={profile.mean_fog_haze_proxy:.2f} "
                    f"> {self.HIGH_FOG_THRESHOLD} may indicate heavy fog or haze "
                    f"that could degrade optical flow quality (correlation-based "
                    f"proxy; implementation extension beyond policy spec)"
                ),
                evidence_level="HEURISTIC",
                confidence=0.45,
                risk=(
                    "CMC may be unreliable under heavy fog; "
                    "optical flow estimation degrades. "
                    "If camera IS moving under fog, disabling CMC may hurt more. "
                    "fog_haze_proxy is not a trained classifier; false positives "
                    "are possible on well-lit uniform scenes. "
                    "This rule is an implementation extension not in the policy spec. "
                    "Validate empirically per dataset before applying."
                ),
                theory_reference="DOMAIN_AWARE_THEORY.md Section 4, Rule 6",
            ))

        # ------------------------------------------------------------------ #
        # Rule 7: High low_confidence_ratio → enable two-stage matching       #
        # Theory: DOMAIN_AWARE_THEORY.md Section 4, Rule 7 (ByteTrack rule)   #
        # Corresponds to policy spec Rule 6.                                  #
        # ------------------------------------------------------------------ #
        if (profile.mean_low_confidence_ratio is not None and
                profile.mean_low_confidence_ratio > self.HIGH_LOW_CONF_RATIO):
            recs.append(ParameterRecommendation(
                parameter="two_stage_matching",
                suggested_value=True,
                trigger_condition=(
                    f"mean_low_confidence_ratio={profile.mean_low_confidence_ratio:.2f} "
                    f"> {self.HIGH_LOW_CONF_RATIO} suggests substantial low-confidence "
                    f"detection band that may correlate with recoverable true objects "
                    f"in Stage 2 (correlation-based)"
                ),
                evidence_level="EMPIRICALLY_SUPPORTED",
                confidence=0.75,
                risk=(
                    "Second-stage matching with low-confidence detections "
                    "may increase FP rate in clean scenes. "
                    "Backfire when crowding_score > 0.30: Stage 2 IoU cost "
                    "matrix becomes highly ambiguous. "
                    "Applies only to ByteTrack and BoT-SORT. "
                    "Validate empirically per dataset before applying."
                ),
                theory_reference="DOMAIN_AWARE_THEORY.md Section 4, Rule 7",
            ))

        # ------------------------------------------------------------------ #
        # Rule 8: High camera motion → enable CMC                             #
        # Theory: DOMAIN_AWARE_THEORY.md Section 4, Rule 8                    #
        # Corresponds to policy spec Rule 5.                                  #
        # ------------------------------------------------------------------ #
        if (profile.mean_global_optical_flow_magnitude is not None and
                profile.mean_global_optical_flow_magnitude > self.HIGH_FLOW_THRESHOLD):
            cmc_trackers = ["BoT-SORT", "StrongSORT"]
            recs.append(ParameterRecommendation(
                parameter="cmc_activation",
                suggested_value=True,
                trigger_condition=(
                    f"mean_global_optical_flow_magnitude="
                    f"{profile.mean_global_optical_flow_magnitude:.1f} "
                    f"> {self.HIGH_FLOW_THRESHOLD} px/frame suggests significant "
                    f"camera motion that may correlate with IoU degradation without "
                    f"CMC (correlation-based; Tier B feature)"
                ),
                evidence_level="EMPIRICALLY_SUPPORTED",
                confidence=0.78,
                risk=(
                    "CMC backfire risk when object motion dominates background motion "
                    "(Theory Section 4.5). Check std_global_optical_flow_magnitude. "
                    "Not applicable to SORT, ByteTrack, DeepSORT, OC-SORT, "
                    "Deep OC-SORT — only BoT-SORT and StrongSORT support CMC. "
                    "Validate empirically per dataset before applying."
                ),
                theory_reference="DOMAIN_AWARE_THEORY.md Section 4, Rule 8",
            ))

        return recs
