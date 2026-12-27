# Gerado por scripts/build_plugin.py no repositório do agente. Não editar aqui.
"""Versioned, transport-independent contracts; no raw source or credentials."""

from enum import StrEnum
from typing import Literal, Self

from publicador_core.contratos import BaseModel, ConfigDict, Field, model_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", hide_input_in_errors=True)


class CheckStatus(StrEnum):
    PASS = "PASS"
    FAIL = "FAIL"
    UNKNOWN = "UNKNOWN"
    NOT_RUN = "NOT_RUN"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class Compatibility(StrEnum):
    SUPPORTED = "SUPPORTED"
    UNSUPPORTED = "UNSUPPORTED"
    INCONCLUSIVE = "INCONCLUSIVE"


class Severity(StrEnum):
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


class InspectionError(Contract):
    code: Literal[
        "PROJECT_NOT_FOUND",
        "PATH_NOT_ALLOWED",
        "INVALID_MANIFEST",
        "READ_LIMIT_EXCEEDED",
        "UNSUPPORTED_FILE_LAYOUT",
        "IO_ERROR",
        "INVALID_INPUT",
        "INTERNAL_ERROR",
    ]
    message: str


class Evidence(Contract):
    path: str
    line: int | None = Field(default=None, ge=1)


class Finding(Contract):
    code: str
    severity: Severity
    message: str
    recommendation: str
    evidence: list[Evidence] = Field(default_factory=list)


class Check(Contract):
    code: str
    status: CheckStatus
    message: str


class Dependency(Contract):
    name: str
    declared_version: str
    section: Literal["dependencies", "devDependencies"]


class Stack(Contract):
    framework: Literal["nextjs", "vite", "static_vercel", "unknown"]
    language: Literal["typescript", "javascript", "unknown"]
    frontend_language: Literal["html_javascript", "typescript_react", "javascript_react", "unknown"]
    backend_language: Literal["typescript", "javascript", "unknown"]
    package_manager: Literal["npm", "pnpm", "yarn", "bun", "unknown"]
    next_version_declared: str | None = None
    node_version_declared: str | None = None
    dependencies: list[Dependency] = Field(default_factory=list)
    integrations_detected: list[Literal["supabase", "google", "openai", "anthropic"]] = Field(
        default_factory=list
    )


class Coverage(Contract):
    complete: bool
    files_analyzed: int = Field(ge=0)
    paths_observed: int = Field(ge=0)
    bytes_read: int = Field(ge=0)
    skipped: dict[str, int]
    fingerprint_scope: str = (
        "Somente conteúdo permitido lido, caminhos observados e cobertura; "
        "exclui valores de .env, credenciais e arquivos ignorados."
    )


EnvExposure = Literal["public", "server"]
EnvKind = Literal["secret", "config", "platform_provided"]
EnvRuntime = Literal["browser", "vercel_function", "supabase_function", "nextjs", "unknown"]
EnvDestination = Literal[
    "vercel_public", "vercel_server", "supabase_function_secret", "platform", "review"
]
EnvProvider = Literal["anthropic", "openai", "supabase", "google", "github", "stripe", "other"]


class EnvReference(Contract):
    """A configuration name the code reads. Values are never read or returned."""

    name: str = Field(pattern=r"^[A-Z][A-Z0-9_]{0,63}$")
    exposure: EnvExposure
    kind: EnvKind
    runtime: EnvRuntime
    destination: EnvDestination
    provider: EnvProvider
    evidence: list[Evidence] = Field(min_length=1, max_length=3)


class EnvironmentInventory(Contract):
    references: list[EnvReference] = Field(default_factory=list, max_length=100)
    # Public names that look like credentials are reported by finding only, never by name.
    public_secret_names_omitted: int = Field(default=0, ge=0)
    truncated: bool = False
    values_read: Literal[False] = False


class ArchitectureAssessment(Contract):
    recommendation: Literal["KEEP_CURRENT", "UNDETERMINED"]
    pattern_supported_by_vercel: bool | None
    migration_to_nextjs_required: bool | None
    runtime_verified: Literal[False] = False
    reasons: list[str]
    suitable_for: list[str]
    consider_nextjs_when: list[str]


class InspectionResult(Contract):
    schema_version: Literal["1.1"] = "1.1"
    inspection_id: str
    ruleset_version: Literal["nextjs-vite-static-vercel/3"] = "nextjs-vite-static-vercel/3"
    source_fingerprint: str
    scope: Literal["STATIC_ONLY"] = "STATIC_ONLY"
    coverage: Coverage
    stack: Stack
    architecture: ArchitectureAssessment
    compatibility: Compatibility
    checks: list[Check]
    findings: list[Finding]
    environment: EnvironmentInventory = Field(default_factory=EnvironmentInventory)
    next_actions: list[str]
    limitations: list[str]


class InspectionResponse(Contract):
    outcome: Literal["SUCCESS", "ERROR"]
    result: InspectionResult | None = None
    error: InspectionError | None = None

    @model_validator(mode="after")
    def consistent_outcome(self) -> Self:
        if self.outcome == "SUCCESS" and (self.result is None or self.error is not None):
            raise ValueError("SUCCESS requires a result and no error")
        if self.outcome == "ERROR" and (self.error is None or self.result is not None):
            raise ValueError("ERROR requires an error and no result")
        return self
