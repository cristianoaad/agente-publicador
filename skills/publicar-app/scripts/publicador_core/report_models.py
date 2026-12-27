# Gerado por scripts/build_plugin.py no repositório do agente. Não editar aqui.
"""Presentation contracts derived from a single validated inspection."""

from typing import Literal, Self

from publicador_core.contratos import Field, model_validator

from publicador_core.models import (
    CheckStatus,
    Contract,
    Evidence,
    InspectionError,
    InspectionResponse,
    Severity,
)

ReportMode = Literal["simple", "technical"]
ReportFormat = Literal["text", "html", "pdf"]


class ReportCheck(Contract):
    code: str
    status: CheckStatus
    status_label: str
    label: str
    simple_message: str
    technical_message: str


class ReportFinding(Contract):
    code: str
    severity: Severity
    severity_label: str
    simple_message: str
    technical_message: str
    simple_recommendation: str
    technical_recommendation: str
    evidence: list[Evidence]


class ReportEnvironmentItem(Contract):
    """One configuration name and where its value belongs; the value is never known."""

    name: str
    kind_label: str
    destination_label: str
    simple_note: str
    technical_label: str
    evidence: list[Evidence]


class ReportDocument(Contract):
    report_version: Literal["1.0"] = "1.0"
    title: str = Field(min_length=1, max_length=120)
    source: InspectionResponse
    headline: str
    summary: str
    compatibility_label: str
    framework_label: str
    architecture_heading: str
    architecture_summary: str
    scope_notice: str
    coverage_notice: str
    counts: dict[CheckStatus, int]
    checks: list[ReportCheck]
    findings: list[ReportFinding]
    environment: list[ReportEnvironmentItem] = Field(default_factory=list)
    environment_public_secrets_omitted: int = Field(default=0, ge=0)
    environment_truncated: bool = False
    next_actions: list[str]
    limitations: list[str]
    simple_next_actions: list[str]
    simple_limitations: list[str]
    error_message: str | None = None


class ReportOutput(Contract):
    report_version: Literal["1.0"] = "1.0"
    source_outcome: Literal["SUCCESS", "ERROR"]
    source_inspection_id: str | None
    source_fingerprint: str | None
    format: ReportFormat
    mode: ReportMode
    mime_type: Literal["text/plain", "text/html", "application/pdf"]
    content_encoding: Literal["utf-8", "base64"] = "utf-8"
    content: str


class ReportOptions(Contract):
    mode: ReportMode = "simple"
    format: ReportFormat = "html"
    title: str = Field(default="Aplicativo analisado", strict=True, min_length=1, max_length=120)


class ReportResponse(Contract):
    """outcome describes report generation; source_outcome describes the inspection."""

    outcome: Literal["SUCCESS", "ERROR"]
    report: ReportOutput | None = None
    error: InspectionError | None = None

    @model_validator(mode="after")
    def consistent_outcome(self) -> Self:
        if self.outcome == "SUCCESS" and (self.report is None or self.error is not None):
            raise ValueError("SUCCESS requires report and no error")
        if self.outcome == "ERROR" and (self.error is None or self.report is not None):
            raise ValueError("ERROR requires error and no report")
        return self
