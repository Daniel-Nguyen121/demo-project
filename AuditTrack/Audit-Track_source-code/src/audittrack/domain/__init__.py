"""
AuditTrack domain-aware extension.

This subpackage is optional — all existing AuditTrack functionality
works without importing this module.

Provides:
    - FrameDomainContext, TrackLocalContext, SequenceDomainProfile, DomainMetadata
    - DomainContextExtractor (Tier A/B/C)
    - DomainConditionedAnalyzer
    - DomainParameterRecommender
    - DomainAwareExplainer
"""

from .schemas import (
    FrameDomainContext,
    TrackLocalContext,
    SequenceDomainProfile,
    DomainMetadata,
    ParameterRecommendation,
    WeatherLabel,
    TimeOfDay,
    SceneType,
)
from .extractors import DomainContextExtractor
from .analysis import DomainConditionedAnalyzer
from .recommend import DomainParameterRecommender
from .explainer import DomainAwareExplainer

__all__ = [
    "FrameDomainContext",
    "TrackLocalContext",
    "SequenceDomainProfile",
    "DomainMetadata",
    "ParameterRecommendation",
    "WeatherLabel",
    "TimeOfDay",
    "SceneType",
    "DomainContextExtractor",
    "DomainConditionedAnalyzer",
    "DomainParameterRecommender",
    "DomainAwareExplainer",
]
