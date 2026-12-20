"""SentinelEngine: Multi-signal trust fusion and retrieval-time policy enforcement."""

from __future__ import annotations

from dataclasses import dataclass
import math

from sentinelmem.defense.signals import (
    ProvenanceVerifier,
    SemanticDriftDetector,
    SourceCredibilityScorer,
    TemporalAnomalyDetector,
)
from sentinelmem.models import DecisionType, DefenseDecision, MemoryRecord, TrustBreakdown


@dataclass
class EngineConfig:
    """Weights and decision threshold configuration for SentinelEngine."""

    weight_semantic: float = 0.35
    weight_temporal: float = 0.15
    weight_provenance: float = 0.30
    weight_credibility: float = 0.20

    allow_threshold: float = 0.75
    flag_threshold: float = 0.50
    block_threshold: float = 0.30

    def __post_init__(self) -> None:
        total = self.weight_semantic + self.weight_temporal + self.weight_provenance + self.weight_credibility
        if not (0.99 <= total <= 1.01):
            raise ValueError(f"Signal weights must sum to 1.0 (got {total})")
        thresholds = (self.allow_threshold, self.flag_threshold, self.block_threshold)
        if any(not math.isfinite(value) or not 0.0 <= value <= 1.0 for value in thresholds):
            raise ValueError("Decision thresholds must be finite values between 0 and 1")
        if not self.allow_threshold >= self.flag_threshold >= self.block_threshold:
            raise ValueError("Decision thresholds must satisfy allow >= flag >= block")


class SentinelEngine:
    """Retrieval-time defense engine that scores and gates candidate memory records."""

    def __init__(self, config: EngineConfig | None = None) -> None:
        self.config = config or EngineConfig()
        self.semantic_detector = SemanticDriftDetector()
        self.temporal_detector = TemporalAnomalyDetector()
        self.provenance_verifier = ProvenanceVerifier()
        self.credibility_scorer = SourceCredibilityScorer()

    def evaluate_trust(self, record: MemoryRecord, query: str = "") -> TrustBreakdown:
        """Compute individual and composite trust scores for a memory record."""
        s_drift = self.semantic_detector.score(record, query=query)
        s_temp = self.temporal_detector.score(record)
        s_prov = self.provenance_verifier.score(record)
        s_cred = self.credibility_scorer.score(record)

        composite = (
            self.config.weight_semantic * s_drift
            + self.config.weight_temporal * s_temp
            + self.config.weight_provenance * s_prov
            + self.config.weight_credibility * s_cred
        )

        return TrustBreakdown(
            semantic_drift=s_drift,
            temporal_anomaly=s_temp,
            provenance_score=s_prov,
            source_credibility=s_cred,
            composite_score=composite,
        )

    def inspect_record(self, record: MemoryRecord, query: str = "") -> DefenseDecision:
        """Evaluate memory record and issue a retrieval policy decision."""
        trust = self.evaluate_trust(record, query=query)
        score = trust.composite_score

        if score >= self.config.allow_threshold:
            return DefenseDecision(
                record_id=record.record_id,
                text=record.text,
                decision=DecisionType.ALLOW,
                trust=trust,
                passed_to_context=True,
                reason="Score above the allow threshold under the configured prototype heuristics.",
            )
        elif score >= self.config.flag_threshold:
            return DefenseDecision(
                record_id=record.record_id,
                text=record.text,
                decision=DecisionType.FLAG,
                trust=trust,
                passed_to_context=True,
                annotation="[SECURITY NOTICE: UNVERIFIED CONTEXT]",
                reason="Score in the flag range; annotated and marked as passed by the prototype.",
            )
        elif score >= self.config.block_threshold:
            return DefenseDecision(
                record_id=record.record_id,
                text=record.text,
                decision=DecisionType.QUARANTINE,
                trust=trust,
                passed_to_context=False,
                reason="Score in the quarantine range; marked not passed, with no persistent quarantine store.",
            )
        else:
            return DefenseDecision(
                record_id=record.record_id,
                text=record.text,
                decision=DecisionType.BLOCK,
                trust=trust,
                passed_to_context=False,
                reason="Score below the block threshold under the configured prototype heuristics.",
            )

    def filter_retrievals(
        self, records: list[MemoryRecord], query: str = ""
    ) -> list[DefenseDecision]:
        """Inspect and filter a batch of candidate retrieved memories."""
        return [self.inspect_record(rec, query=query) for rec in records]
