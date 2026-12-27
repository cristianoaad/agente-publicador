# Gerado por scripts/build_plugin.py no repositório do agente. Não editar aqui.
"""Conservative static rules. No project code is imported, executed, or returned."""

import json
import re
from pathlib import Path, PurePosixPath
from typing import Any, Literal
from uuid import uuid4

from publicador_core.models import (
    ArchitectureAssessment,
    Check,
    CheckStatus,
    Compatibility,
    Coverage,
    Dependency,
    EnvDestination,
    EnvironmentInventory,
    EnvKind,
    EnvProvider,
    EnvReference,
    EnvRuntime,
    Evidence,
    Finding,
    InspectionError,
    InspectionResponse,
    InspectionResult,
    Severity,
    Stack,
)
from publicador_core.project_reader import ProjectReader, ProjectSnapshot, ReaderError

_TOKEN = re.compile(
    # Style names such as "task-list-container" also contain "sk-". Without a known prefix,
    # only a mix of capitals and digits counts as a key.
    r"(?<![A-Za-z0-9_-])sk-(?:(?:proj|ant)-|(?=[A-Za-z0-9_-]*[A-Z])(?=[A-Za-z0-9_-]*\d))"
    r"[A-Za-z0-9_-]{12,}|"
    r"AIza[A-Za-z0-9_-]{20,}|"
    r"gh[pousr]_[A-Za-z0-9_]{20,}|github_pat_[A-Za-z0-9_]{20,}|"
    r"sb_secret_[A-Za-z0-9_-]{12,}|GOCSPX-[A-Za-z0-9_-]{12,}|"
    r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----"
)
_ASSIGNMENT = re.compile(
    r"\b(?:api[_-]?key|client[_-]?secret|access[_-]?token|refresh[_-]?token|"
    r"password|service[_-]?role[_-]?key)\b[\"']?\s*[:=]\s*([\"'])([^\"'\n]{8,})\1",
    re.IGNORECASE,
)
_PUBLIC_SECRET_NAME = re.compile(
    r"\bVITE_[A-Z0-9_]*(?:SECRET|SERVICE_ROLE|PRIVATE|PASSWORD)[A-Z0-9_]*\b|"
    r"\bVITE_[A-Z0-9_]*(?:OPENAI|ANTHROPIC)[A-Z0-9_]*KEY\b"
)
# Inventory of configuration names read by the code (ADR 033). Literal accesses only;
# names are validated before use and values are never read (.env files are excluded).
_ENV_ACCESS = re.compile(
    r"\b(?:import\.meta\.env|process\.env)(?:\.([A-Z][A-Z0-9_]*)\b|"
    r"\[\s*[\"']([A-Z][A-Z0-9_]*)[\"']\s*\])|"
    r"\bDeno\.env\.get\(\s*[\"']([A-Z][A-Z0-9_]*)[\"']\s*\)"
)
_ENV_NAME = re.compile(r"[A-Z][A-Z0-9_]{0,63}\Z")
_ENV_PUBLIC_PREFIXES = ("VITE_", "NEXT_PUBLIC_")
_ENV_PUBLIC_SECRET = re.compile(
    r"\A(?:VITE_|NEXT_PUBLIC_)[A-Z0-9_]*(?:SECRET|SERVICE_ROLE|PRIVATE|PASSWORD)|"
    r"\A(?:VITE_|NEXT_PUBLIC_)[A-Z0-9_]*(?:OPENAI|ANTHROPIC)[A-Z0-9_]*KEY"
)
_ENV_SECRET = re.compile(r"KEY|SECRET|TOKEN|PASSWORD|PASSWD|PRIVATE|CREDENTIAL|SERVICE_ROLE|DSN")
_ENV_PUBLIC_KEY = re.compile(r"(?:ANON_KEY|PUBLISHABLE_KEY|PUBLIC_KEY|SITE_KEY)\Z")
# Set by the build tool or the platform; never configured by the owner.
_ENV_BUILTINS = frozenset(
    {
        "MODE",
        "DEV",
        "PROD",
        "SSR",
        "BASE_URL",
        "NODE_ENV",
        "CI",
        "TZ",
        "PORT",
        "VERCEL",
        "VERCEL_ENV",
        "VERCEL_URL",
        "VERCEL_REGION",
        "VERCEL_BRANCH_URL",
        "VERCEL_PROJECT_PRODUCTION_URL",
        "DENO_DEPLOYMENT_ID",
        "SB_REGION",
        "SB_EXECUTION_ID",
    }
)
_ENV_BUILTIN_PREFIXES = ("VERCEL_GIT_",)
# Injected by Supabase into every Edge Function.
_SUPABASE_FUNCTION_PROVIDED = frozenset(
    {"SUPABASE_URL", "SUPABASE_ANON_KEY", "SUPABASE_SERVICE_ROLE_KEY", "SUPABASE_DB_URL"}
)
_ENV_PROVIDERS: tuple[tuple[str, EnvProvider], ...] = (
    ("ANTHROPIC", "anthropic"),
    ("CLAUDE", "anthropic"),
    ("OPENAI", "openai"),
    ("SUPABASE", "supabase"),
    ("GOOGLE", "google"),
    ("GCP", "google"),
    ("FIREBASE", "google"),
    ("GITHUB", "github"),
    ("STRIPE", "stripe"),
)
_ENV_SERVER_DESTINATIONS: dict[EnvRuntime, EnvDestination] = {
    "supabase_function": "supabase_function_secret",
    "vercel_function": "vercel_server",
    "nextjs": "vercel_server",
}
_ENV_MAX_REFERENCES = 100
_ENV_MAX_EVIDENCE = 3
_SECRETS_ACTION = (
    "Gravar cada segredo de servidor no destino indicado pelo proprietário, fora do chat, "
    "e conferir depois somente pelo nome."
)
# Meta-frameworks built on Vite have their own server/runtime model; not the SPA profile.
_VITE_META_FRAMEWORKS = (
    "@sveltejs/kit",
    "nuxt",
    "astro",
    "@remix-run/dev",
    "@react-router/dev",
    "@solidjs/start",
    "@tanstack/react-start",
    "@tanstack/start",
    "vike",
)
_CLIENT_ROUTERS = ("react-router-dom", "react-router", "@tanstack/react-router", "wouter")
_VITE_BUILD = re.compile(
    r"(?:tsc(?: -b| --build| --noEmit)?(?: -p [A-Za-z0-9_./-]+)? && )?vite build"
    r"(?: --mode [A-Za-z0-9_-]+)?\Z"
)
_CATCH_ALL_SOURCES = {"/(.*)", "/:path*", "/:path(.*)", "/*", "/(.+)", "/:path+"}
_SAFE_NAME = re.compile(r"(?:@[a-z0-9_.-]+/)?[a-z0-9_.-]{1,100}\Z")
_MAX_NAME_WORDS = 4
_SAFE_VERSION = re.compile(r"[0-9.*^~<>=| xXv-]{1,80}\Z")
_SOURCE_SUFFIXES = {".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".html", ".json"}
_LIMITATIONS = [
    "Inspeção estática: nenhum script, configuração executável ou dependência foi executado.",
    "Build, tipos, login, persistência, autorização, deploy e acesso ao app não foram testados.",
    "Versões e configurações declaradas não comprovam compatibilidade real das dependências.",
    "Detecção de segredos é heurística, pode gerar falsos positivos e não cobre todo segredo.",
    "O inventário de configurações cobre acessos literais (import.meta.env, process.env, "
    "Deno.env.get); acessos dinâmicos ou desestruturados não são listados.",
    "Ausência de achados não comprova segurança; cobertura exclui arquivos e valores protegidos.",
    "A avaliação usa estrutura observada; os requisitos completos do produto são desconhecidos.",
]


def _safe_version(value: object) -> str:
    if isinstance(value, str) and _SAFE_VERSION.fullmatch(value):
        return value
    return "[versão não convencional omitida]"


def _safe_path(value: str) -> str:
    if (
        len(value) <= 200
        and re.fullmatch(r"[A-Za-z0-9_./@ ()-]+", value)
        # A name that reads like a sentence could carry instructions to the model.
        and all(len(part.split()) <= _MAX_NAME_WORDS for part in value.split("/"))
        and not _TOKEN.search(value)
    ):
        return value
    return "[caminho omitido]"


def _object_json(raw: str) -> dict[str, Any]:
    def unique_object(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
        result: dict[str, Any] = {}
        for key, item in pairs:
            if key in result:
                raise ValueError("Duplicate JSON key")
            result[key] = item
        return result

    def reject_constant(value: str) -> None:
        raise ValueError("Non-JSON constant")

    value: Any = json.loads(raw, object_pairs_hook=unique_object, parse_constant=reject_constant)
    if not isinstance(value, dict):
        raise ValueError("Expected an object")
    return value


def _manifest(raw: str) -> dict[str, Any]:
    value = _object_json(raw)
    for key in ("dependencies", "devDependencies", "scripts", "engines"):
        section = value.get(key, {})
        if not isinstance(section, dict) or not all(
            isinstance(k, str) and isinstance(v, str) for k, v in section.items()
        ):
            raise ValueError("Invalid manifest field")
    if "packageManager" in value and not isinstance(value["packageManager"], str):
        raise ValueError("Invalid manager")
    return value


def _vite_react_ready(manifest: dict[str, Any]) -> bool:
    deps = manifest.get("dependencies", {}) | manifest.get("devDependencies", {})
    return all(name in deps for name in ("vite", "react", "react-dom"))


def _profile_supported(framework: str, manifest: dict[str, Any]) -> bool:
    if framework == "vite":
        return _vite_react_ready(manifest)
    return framework in {"nextjs", "static_vercel"}


def _architecture(framework: str, supported: bool) -> ArchitectureAssessment:
    if framework == "vite" and supported:
        return ArchitectureAssessment(
            recommendation="KEEP_CURRENT",
            pattern_supported_by_vercel=True,
            migration_to_nextjs_required=False,
            reasons=[
                "Vite + React é publicado pela Vercel como site estático (SPA).",
                "Manter o formato preserva a edição contínua na ferramenta em que o app nasceu.",
                "Ajustes de publicação (reescrita SPA, funções em api/) são diffs pequenos; "
                "não justificam reescrever em Next.js.",
                "Com Supabase no navegador, a proteção dos dados depende de RLS em cada tabela.",
                "Suporte do padrão não confirma funcionamento ou segurança deste projeto.",
            ],
            suitable_for=[
                "Ferramentas, dashboards, formulários e CRUD com dados via Supabase ou api/.",
                "Interfaces que não dependem de renderização no servidor.",
            ],
            consider_nextjs_when=[
                "Houver requisito concreto de SEO dinâmico ou renderização no servidor.",
                "Uma comparação de benefício, esforço e risco justificar a migração aprovada.",
            ],
        )
    if framework == "static_vercel":
        return ArchitectureAssessment(
            recommendation="KEEP_CURRENT",
            pattern_supported_by_vercel=True,
            migration_to_nextjs_required=False,
            reasons=[
                "Páginas estáticas com funções JavaScript/TypeScript em api/ são um padrão Vercel.",
                "A estrutura, por si só, não justifica reescrever o app em Next.js.",
                "Supabase Auth pode ser integrado ao frontend e ao backend existentes; "
                "a autorização precisa ser validada no backend.",
                "Suporte do padrão não confirma funcionamento ou segurança deste projeto.",
            ],
            suitable_for=[
                "Ferramentas pessoais, formulários, dashboards e CRUD com backend por HTTP.",
                "Interfaces que podem ser entregues como arquivos estáticos.",
            ],
            consider_nextjs_when=[
                "Houver requisito concreto de renderização no servidor ou SEO dinâmico.",
                "Rotas, layouts e composição da interface justificarem um framework integrado.",
                "Uma comparação de benefício, esforço e risco justificar a migração aprovada.",
            ],
        )
    if framework == "nextjs":
        return ArchitectureAssessment(
            recommendation="KEEP_CURRENT",
            pattern_supported_by_vercel=True,
            migration_to_nextjs_required=False,
            reasons=["Next.js é um padrão suportado pela Vercel; os testes reais estão pendentes."],
            suitable_for=["Aplicações React com rotas, layouts e recursos de servidor integrados."],
            consider_nextjs_when=[],
        )
    return ArchitectureAssessment(
        recommendation="UNDETERMINED",
        pattern_supported_by_vercel=None,
        migration_to_nextjs_required=None,
        reasons=["O projeto não corresponde aos perfis desta versão; requer avaliação própria."],
        suitable_for=[],
        consider_nextjs_when=[
            "Somente após avaliar requisitos e impacto; não migrar automaticamente."
        ],
    )


class _Assessment:
    def __init__(self) -> None:
        self.checks: list[Check] = []
        self.findings: list[Finding] = []

    def check(self, code: str, status: CheckStatus, message: str) -> None:
        self.checks.append(Check(code=code, status=status, message=message))

    def finding(
        self,
        code: str,
        message: str,
        recommendation: str,
        path: str,
        severity: Severity = Severity.MEDIUM,
        line: int | None = None,
    ) -> None:
        self.findings.append(
            Finding(
                code=code,
                severity=severity,
                message=message,
                recommendation=recommendation,
                evidence=[Evidence(path=_safe_path(path), line=line)],
            )
        )


def _stack(manifest: dict[str, Any], snapshot: ProjectSnapshot) -> Stack:
    dependencies = manifest.get("dependencies", {}) | manifest.get("devDependencies", {})
    paths = set(snapshot.files)
    functions = any(
        p.startswith("api/")
        and PurePosixPath(p).suffix in {".js", ".ts", ".mjs", ".cjs"}
        and not p.endswith(".d.ts")
        for p in paths
    )
    meta_framework = any(name in dependencies for name in _VITE_META_FRAMEWORKS)
    framework = (
        "nextjs"
        if "next" in dependencies
        else "unknown"
        if meta_framework
        else "vite"
        if "vite" in dependencies
        else "static_vercel"
        if functions and {"index.html", "public/index.html"} & paths
        else "unknown"
    )
    managers = {
        manager
        for filename, manager in (
            ("package-lock.json", "npm"),
            ("pnpm-lock.yaml", "pnpm"),
            ("yarn.lock", "yarn"),
            ("bun.lock", "bun"),
            ("bun.lockb", "bun"),
        )
        if filename in snapshot.observed_paths
    }
    declared_manager = manifest.get("packageManager", "").split("@", 1)[0]
    if declared_manager in {"npm", "pnpm", "yarn", "bun"}:
        managers.add(declared_manager)
    manager = next(iter(managers)) if len(managers) == 1 else "unknown"
    integrations = []
    for label, prefixes in (
        ("supabase", ("@supabase/",)),
        ("google", ("googleapis", "google-auth-library")),
        ("openai", ("openai",)),
        ("anthropic", ("@anthropic-ai/",)),
    ):
        if any(name.startswith(prefixes) for name in dependencies):
            integrations.append(label)
    sections: tuple[Literal["dependencies", "devDependencies"], ...] = (
        "dependencies",
        "devDependencies",
    )
    language = (
        "typescript"
        if "typescript" in dependencies
        or any(PurePosixPath(p).suffix in {".ts", ".tsx"} for p in paths)
        else "javascript"
        if functions or dependencies
        else "unknown"
    )
    vite_react = framework == "vite" and _vite_react_ready(manifest)
    return Stack.model_validate(
        {
            "framework": framework,
            "language": language,
            "frontend_language": "typescript_react"
            if framework == "nextjs" or (vite_react and language == "typescript")
            else "javascript_react"
            if vite_react
            else "html_javascript"
            if framework == "static_vercel"
            else "unknown",
            "backend_language": "typescript"
            if any(
                p.startswith("api/") and p.endswith(".ts") and not p.endswith(".d.ts")
                for p in paths
            )
            else "javascript"
            if functions
            else "unknown",
            "package_manager": manager,
            "next_version_declared": _safe_version(dependencies["next"])
            if "next" in dependencies
            else None,
            "node_version_declared": _safe_version(manifest["engines"]["node"])
            if "node" in manifest.get("engines", {})
            else None,
            "dependencies": [
                Dependency(
                    name=name
                    if _SAFE_NAME.fullmatch(name) and not _TOKEN.search(name)
                    else "[nome omitido]",
                    declared_version=_safe_version(version),
                    section=section,
                )
                for section in sections
                for name, version in sorted(manifest.get(section, {}).items())
            ],
            "integrations_detected": integrations,
        }
    )


def _common_rules(a: _Assessment, manifest: dict[str, Any], snapshot: ProjectSnapshot) -> None:
    a.check(
        "READ_COVERAGE",
        CheckStatus.PASS if snapshot.complete else CheckStatus.UNKNOWN,
        "Cobertura de leitura completa dentro da política."
        if snapshot.complete
        else "A leitura foi parcial; consulte limites e exclusões registrados na cobertura.",
    )
    if "workspaces" in manifest:
        a.check(
            "SINGLE_PROJECT", CheckStatus.UNKNOWN, "Workspaces não são homologados nesta versão."
        )
    else:
        a.check("SINGLE_PROJECT", CheckStatus.PASS, "Manifesto sem workspaces declarados.")
    managers = {
        manager
        for filename, manager in (
            ("package-lock.json", "npm"),
            ("pnpm-lock.yaml", "pnpm"),
            ("yarn.lock", "yarn"),
            ("bun.lock", "bun"),
            ("bun.lockb", "bun"),
        )
        if filename in snapshot.observed_paths
    }
    declared_manager = manifest.get("packageManager", "").split("@", 1)[0]
    if declared_manager:
        managers.add(declared_manager)
    if len(managers) > 1:
        a.check(
            "PACKAGE_MANAGER_DECLARATIONS",
            CheckStatus.UNKNOWN,
            "Foram observadas declarações conflitantes de gerenciadores de pacotes.",
        )
    lock = snapshot.files.get("package-lock.json")
    if lock is None:
        if manifest.get("dependencies") or manifest.get("devDependencies"):
            a.check("DEPENDENCY_LOCK", CheckStatus.UNKNOWN, "Não foi lido um lockfile npm.")
            a.finding(
                "MISSING_NPM_LOCK",
                "Instalação reproduzível não foi confirmada.",
                "Revisar e versionar o lockfile antes de executar um build isolado.",
                "package.json",
            )
        else:
            a.check("DEPENDENCY_LOCK", CheckStatus.NOT_APPLICABLE, "Sem dependências declaradas.")
    else:
        try:
            data = _object_json(lock)
            packages = data.get("packages")
            if not isinstance(packages, dict) or not isinstance(packages.get(""), dict):
                raise ValueError("Unsupported lock format")
            locked_root = packages[""]
            matches = all(
                locked_root.get(section, {}) == manifest.get(section, {})
                for section in ("dependencies", "devDependencies")
            )
            a.check(
                "DEPENDENCY_LOCK",
                CheckStatus.PASS if matches else CheckStatus.FAIL,
                "Declarações do manifesto e raiz do lockfile coincidem; resolução não testada."
                if matches
                else "O manifesto e a raiz do lockfile declaram dependências diferentes.",
            )
        except (ValueError, RecursionError):
            a.check(
                "DEPENDENCY_LOCK", CheckStatus.UNKNOWN, "Lockfile inválido ou formato não avaliado."
            )
    if "vercel.json" in snapshot.files:
        try:
            config = _object_json(snapshot.files["vercel.json"])
            for key in ("outputDirectory", "buildCommand", "framework"):
                if key in config and config[key] is not None and not isinstance(config[key], str):
                    raise ValueError("Invalid config")
            output = config.get("outputDirectory")
            if isinstance(output, str) and (
                ".." in PurePosixPath(output.replace("\\", "/")).parts
                or output.startswith(("/", "\\"))
                or ":" in output
            ):
                raise ValueError("Unsafe output")
            a.check(
                "VERCEL_CONFIG",
                CheckStatus.PASS,
                "Configuração JSON legível; validade completa na plataforma ainda não testada.",
            )
            if any(key in config for key in ("framework", "buildCommand", "outputDirectory")):
                a.check(
                    "DEPLOYMENT_OVERRIDES",
                    CheckStatus.UNKNOWN,
                    "Configurações Vercel substituem padrões de framework, build ou saída; "
                    "a configuração efetiva exige validação própria.",
                )
        except (ValueError, RecursionError):
            a.check(
                "VERCEL_CONFIG", CheckStatus.FAIL, "Configuração Vercel inválida ou não avaliada."
            )
            a.finding(
                "INVALID_VERCEL_CONFIG",
                "A configuração de publicação precisa de revisão.",
                "Revisar os campos e validar o build em ambiente isolado.",
                "vercel.json",
            )
    else:
        a.check(
            "VERCEL_CONFIG",
            CheckStatus.NOT_APPLICABLE,
            "Sem vercel.json; configuração automática ou do painel não foi avaliada.",
        )


def _spa_routing_rules(
    a: _Assessment, manifest: dict[str, Any], snapshot: ProjectSnapshot, has_api: bool
) -> None:
    deps = manifest.get("dependencies", {}) | manifest.get("devDependencies", {})
    if not any(name in deps for name in _CLIENT_ROUTERS):
        a.check(
            "SPA_ROUTING",
            CheckStatus.NOT_APPLICABLE,
            "Nenhum roteador no navegador declarado; links diretos não dependem de reescrita.",
        )
        return
    rewrites: object = []
    if "vercel.json" in snapshot.files:
        try:
            rewrites = _object_json(snapshot.files["vercel.json"]).get("rewrites", [])
        except (ValueError, RecursionError):
            a.check(
                "SPA_ROUTING", CheckStatus.UNKNOWN, "vercel.json ilegível; rotas não avaliadas."
            )
            return
    if not isinstance(rewrites, list) or not all(
        isinstance(r, dict)
        and isinstance(r.get("source"), str)
        and isinstance(r.get("destination"), str)
        for r in rewrites
    ):
        a.check(
            "SPA_ROUTING", CheckStatus.UNKNOWN, "Formato de reescritas não avaliado nesta versão."
        )
        return
    spa_index = next(
        (i for i, r in enumerate(rewrites) if r["destination"] in {"/index.html", "/"}), None
    )
    if spa_index is None:
        a.check(
            "SPA_ROUTING",
            CheckStatus.FAIL,
            "Roteador no navegador sem reescrita para index.html; links diretos retornam 404.",
        )
        a.finding(
            "SPA_REWRITE_MISSING",
            "Abrir ou recarregar uma rota interna (por exemplo, /clientes) retorna 404 na Vercel.",
            "Propor vercel.json com reescrita para /index.html que não capture /api/.",
            "vercel.json" if "vercel.json" in snapshot.files else "package.json",
        )
        return
    source = rewrites[spa_index]["source"]
    api_first = any(r["source"].startswith("/api") for r in rewrites[:spa_index])
    captures_api = source in _CATCH_ALL_SOURCES and not api_first
    if has_api and captures_api:
        a.check(
            "SPA_ROUTING",
            CheckStatus.UNKNOWN,
            "Reescrita genérica para index.html pode capturar /api/; confirmar no preview.",
        )
        a.finding(
            "SPA_REWRITE_MAY_CAPTURE_API",
            "Chamadas para /api/ podem receber a página do app em vez da função.",
            "Excluir /api/ da reescrita da SPA e confirmar as rotas no preview.",
            "vercel.json",
        )
        return
    a.check(
        "SPA_ROUTING",
        CheckStatus.PASS,
        "Reescrita para index.html declarada; comportamento na plataforma não testado.",
    )


def _public_env_rules(a: _Assessment, snapshot: ProjectSnapshot) -> None:
    found = False
    for path, text in sorted(snapshot.files.items()):
        if PurePosixPath(path).suffix not in _SOURCE_SUFFIXES:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if _PUBLIC_SECRET_NAME.search(line):
                found = True
                a.finding(
                    "PUBLIC_ENV_SECRET_NAME",
                    "Variável VITE_* com nome de segredo vai para o código do navegador; "
                    "nome e valor omitidos.",
                    "Mover a credencial para uma função em api/ e usar só chaves públicas no app.",
                    path,
                    Severity.HIGH,
                    number,
                )
                break
    a.check(
        "PUBLIC_ENV_NAMES",
        CheckStatus.FAIL if found else CheckStatus.PASS,
        "Há variável VITE_* com nome de segredo; tudo que começa com VITE_ é público."
        if found
        else "Nenhuma variável VITE_* com nome de segredo referenciada nos arquivos lidos.",
    )


def _vite_rules(
    a: _Assessment, stack: Stack, manifest: dict[str, Any], snapshot: ProjectSnapshot
) -> None:
    paths = set(snapshot.files)
    a.check(
        "VITE_REACT_DEPENDENCIES",
        CheckStatus.PASS,
        "vite, react e react-dom declarados; resolução não testada.",
    )
    a.check(
        "VITE_ENTRYPOINT",
        CheckStatus.PASS if "index.html" in paths else CheckStatus.UNKNOWN,
        "index.html na raiz observado."
        if "index.html" in paths
        else "index.html na raiz não encontrado; raiz customizada exige avaliação.",
    )
    build = manifest.get("scripts", {}).get("build")
    status = (
        CheckStatus.FAIL
        if not build
        else CheckStatus.PASS
        if _VITE_BUILD.fullmatch(build)
        else CheckStatus.UNKNOWN
    )
    a.check(
        "BUILD_CONFIGURATION",
        status,
        "Script de build Vite convencional declarado."
        if status == CheckStatus.PASS
        else "Script ausente ou customizado requer revisão.",
    )
    if stack.language == "typescript":
        a.check(
            "TYPESCRIPT_CONFIG",
            CheckStatus.PASS if "tsconfig.json" in paths else CheckStatus.UNKNOWN,
            "Presença de tsconfig avaliada; tipos não executados.",
        )
    has_api = stack.backend_language != "unknown"
    if has_api:
        a.check(
            "FUNCTIONS_RUNTIME",
            CheckStatus.UNKNOWN,
            "Arquivos JS/TS em api/ detectados; exports e execução não foram validados.",
        )
    _spa_routing_rules(a, manifest, snapshot, has_api)
    _public_env_rules(a, snapshot)
    if "supabase" in stack.integrations_detected:
        a.check(
            "SUPABASE_RLS",
            CheckStatus.NOT_RUN,
            "O app acessa o Supabase pelo navegador; RLS de cada tabela não foi verificado e "
            "é obrigatório antes da publicação.",
        )


def _profile_rules(
    a: _Assessment, stack: Stack, manifest: dict[str, Any], snapshot: ProjectSnapshot
) -> None:
    paths = set(snapshot.files)
    if stack.framework == "vite" and not _vite_react_ready(manifest):
        a.check(
            "FRAMEWORK_PROFILE",
            CheckStatus.FAIL,
            "Vite sem React declarado está fora dos perfis desta versão.",
        )
        return
    if stack.framework not in {"nextjs", "static_vercel", "vite"}:
        a.check("FRAMEWORK_PROFILE", CheckStatus.FAIL, "Estrutura fora dos perfis desta versão.")
        return
    a.check("FRAMEWORK_PROFILE", CheckStatus.PASS, "Padrão arquitetural reconhecido.")
    if stack.package_manager not in {"npm", "unknown"}:
        a.check("PACKAGE_MANAGER", CheckStatus.UNKNOWN, "Gerenciador ainda não homologado.")
    elif stack.package_manager == "unknown" and manifest.get("packageManager"):
        a.check("PACKAGE_MANAGER", CheckStatus.UNKNOWN, "Gerenciadores ausentes ou conflitantes.")
    elif stack.package_manager == "unknown" and (
        manifest.get("dependencies") or manifest.get("devDependencies")
    ):
        a.check(
            "PACKAGE_MANAGER",
            CheckStatus.UNKNOWN,
            "Dependências declaradas sem lockfile nem packageManager; gerenciador não confirmado.",
        )
    else:
        a.check(
            "PACKAGE_MANAGER",
            CheckStatus.PASS,
            "Perfil npm ou instalação padrão da plataforma; nenhuma instalação realizada.",
        )
    if stack.framework == "vite":
        _vite_rules(a, stack, manifest, snapshot)
    elif stack.framework == "nextjs":
        deps = manifest.get("dependencies", {}) | manifest.get("devDependencies", {})
        ready = all(name in deps for name in ("next", "react", "react-dom", "typescript"))
        a.check(
            "NEXT_TYPESCRIPT_DEPENDENCIES",
            CheckStatus.PASS if ready else CheckStatus.FAIL,
            "Dependências básicas declaradas."
            if ready
            else "Faltam dependências básicas do perfil Next.js com TypeScript.",
        )
        a.check(
            "TYPESCRIPT_CONFIG",
            CheckStatus.PASS if "tsconfig.json" in paths else CheckStatus.FAIL,
            "Configuração TypeScript presente."
            if "tsconfig.json" in paths
            else "Configuração TypeScript não encontrada.",
        )
        conventional = any(
            f"{prefix}/page.tsx" in paths and f"{prefix}/layout.tsx" in paths
            for prefix in ("app", "src/app")
        ) or bool({"pages/index.tsx", "src/pages/index.tsx"} & paths)
        a.check(
            "NEXT_ENTRYPOINT",
            CheckStatus.PASS if conventional else CheckStatus.UNKNOWN,
            "Entrada TypeScript convencional reconhecida."
            if conventional
            else "Entrada convencional não encontrada; outros layouts exigem avaliação.",
        )
        build = manifest.get("scripts", {}).get("build")
        status = (
            CheckStatus.PASS
            if build == "next build"
            else (CheckStatus.FAIL if not build else CheckStatus.UNKNOWN)
        )
        a.check(
            "BUILD_CONFIGURATION",
            status,
            "Script convencional declarado."
            if status == CheckStatus.PASS
            else "Script ausente ou customizado requer revisão.",
        )
    else:
        a.check(
            "STATIC_ENTRYPOINT", CheckStatus.PASS, "HTML de origem e arquivos em api/ observados."
        )
        a.check(
            "FUNCTIONS_RUNTIME",
            CheckStatus.UNKNOWN,
            "Arquivos JS/TS em api/ detectados; exports e execução não foram validados.",
        )
        a.check(
            "BUILD_CONFIGURATION",
            CheckStatus.UNKNOWN,
            "Cópia de assets, diretório final e configurações do painel não foram executados.",
        )
        if stack.language == "typescript":
            a.check(
                "TYPESCRIPT_CONFIG",
                CheckStatus.PASS if "tsconfig.json" in paths else CheckStatus.UNKNOWN,
                "Presença de tsconfig avaliada; tipos não executados.",
            )


def _env_runtime(path: str, framework: str) -> EnvRuntime:
    if path.startswith("supabase/functions/"):
        return "supabase_function"
    if path.startswith("api/"):
        return "vercel_function"
    if framework == "nextjs":
        return "nextjs"
    if framework == "vite" and not PurePosixPath(path).name.startswith("vite.config."):
        return "browser"
    return "unknown"


def _env_classification(name: str, runtime: EnvRuntime) -> tuple[EnvKind, EnvDestination]:
    if name.startswith(_ENV_PUBLIC_PREFIXES):
        return "config", "vercel_public"
    if runtime == "supabase_function" and name in _SUPABASE_FUNCTION_PROVIDED:
        return "platform_provided", "platform"
    kind: EnvKind = (
        "secret" if _ENV_SECRET.search(name) and not _ENV_PUBLIC_KEY.search(name) else "config"
    )
    return kind, _ENV_SERVER_DESTINATIONS.get(runtime, "review")


def _env_provider(name: str) -> EnvProvider:
    return next((label for marker, label in _ENV_PROVIDERS if marker in name), "other")


def _environment_rules(
    a: _Assessment, stack: Stack, snapshot: ProjectSnapshot
) -> EnvironmentInventory:
    """List configuration names the code reads and where each must be stored."""
    found: dict[tuple[str, EnvRuntime], list[Evidence]] = {}
    public_secrets: dict[str, Evidence] = {}
    truncated = False
    for path, text in sorted(snapshot.files.items()):
        if PurePosixPath(path).suffix not in _SOURCE_SUFFIXES or path.endswith(".json"):
            continue
        runtime = _env_runtime(path, stack.framework)
        for number, line in enumerate(text.splitlines(), 1):
            for match in _ENV_ACCESS.finditer(line):
                name = next(group for group in match.groups() if group)
                if (
                    not _ENV_NAME.fullmatch(name)
                    or _TOKEN.search(name)
                    or name in _ENV_BUILTINS
                    or name.startswith(_ENV_BUILTIN_PREFIXES)
                ):
                    continue
                if _ENV_PUBLIC_SECRET.search(name):
                    public_secrets.setdefault(name, Evidence(path=_safe_path(path), line=number))
                    continue
                key = (name, runtime)
                if key not in found:
                    if len(found) >= _ENV_MAX_REFERENCES:
                        truncated = True
                        continue
                    found[key] = []
                if len(found[key]) < _ENV_MAX_EVIDENCE:
                    found[key].append(Evidence(path=_safe_path(path), line=number))
    references = []
    for (name, runtime), evidence in sorted(found.items()):
        kind, destination = _env_classification(name, runtime)
        references.append(
            EnvReference(
                name=name,
                exposure="public" if name.startswith(_ENV_PUBLIC_PREFIXES) else "server",
                kind=kind,
                runtime=runtime,
                destination=destination,
                provider=_env_provider(name),
                evidence=evidence,
            )
        )
    inventory = EnvironmentInventory(
        references=references,
        public_secret_names_omitted=len(public_secrets),
        truncated=truncated,
    )
    a.check(
        "RUNTIME_ENV_INVENTORY",
        CheckStatus.PASS if references else CheckStatus.NOT_APPLICABLE,
        f"{len(references)} configurações lidas pelo código foram listadas pelo nome; "
        "nenhum valor foi lido."
        + (" A lista atingiu o limite e está incompleta." if truncated else "")
        if references
        else "Nenhuma configuração de servidor ou pública referenciada nos arquivos lidos.",
    )
    server_secrets = [r for r in references if r.kind == "secret" and r.destination != "review"]
    if server_secrets:
        a.check(
            "RUNTIME_SECRETS_CONFIGURED",
            CheckStatus.NOT_RUN,
            f"{len(server_secrets)} segredos de servidor precisam existir no provedor; presença "
            "e validade não verificadas. Valores não passam pelo diagnóstico nem pelo chat.",
        )
    if public_secrets and stack.framework != "vite":
        # The Vite profile already reports this through PUBLIC_ENV_NAMES.
        first = public_secrets[min(public_secrets)]
        a.finding(
            "PUBLIC_ENV_SECRET_NAME",
            "Variável pública com nome de segredo vai para o código do navegador; "
            "nome e valor omitidos.",
            "Mover a credencial para uma função do servidor e usar só chaves públicas no app.",
            first.path,
            Severity.HIGH,
            first.line,
        )
    review = next((r for r in references if r.destination == "review"), None)
    if review is not None:
        a.finding(
            "ENV_DESTINATION_REVIEW",
            "Há configuração lida em local cujo destino de publicação não foi determinado.",
            "Confirmar onde o valor deve ficar; no navegador só nomes VITE_ ou NEXT_PUBLIC_ "
            "chegam ao app, e eles são públicos.",
            review.evidence[0].path,
            Severity.MEDIUM,
            review.evidence[0].line,
        )
    return inventory


def _secret_rules(a: _Assessment, snapshot: ProjectSnapshot) -> None:
    found = False
    for path, text in sorted(snapshot.files.items()):
        if PurePosixPath(path).suffix not in _SOURCE_SUFFIXES:
            continue
        for number, line in enumerate(text.splitlines(), 1):
            assignment = _ASSIGNMENT.search(line)
            suspicious = bool(_TOKEN.search(line)) or bool(
                assignment
                and not any(
                    placeholder in assignment.group(2).lower()
                    for placeholder in ("example", "placeholder", "your_", "your-", "process.env")
                )
            )
            if suspicious:
                found = True
                a.finding(
                    "POTENTIAL_SECRET",
                    "Possível credencial embutida; valor omitido.",
                    "Revisar em local seguro; se real, revogar e mover para segredo do backend.",
                    path,
                    Severity.HIGH,
                    number,
                )
                break
    a.check(
        "SECRET_SCAN",
        CheckStatus.FAIL if found else CheckStatus.UNKNOWN,
        "Encontrados sinais de credencial; exige revisão."
        if found
        else "Sem padrões conhecidos nos arquivos lidos; ausência de secrets não comprovada.",
    )


def _assess(snapshot: ProjectSnapshot) -> InspectionResult:
    raw = snapshot.files.get("package.json")
    manifest = _manifest(raw) if raw is not None else {}
    stack = _stack(manifest, snapshot)
    if raw is None and stack.framework != "static_vercel":
        raise ValueError("Missing manifest")
    a = _Assessment()
    _common_rules(a, manifest, snapshot)
    _profile_rules(a, stack, manifest, snapshot)
    environment = _environment_rules(a, stack, snapshot)
    _secret_rules(a, snapshot)
    a.check(
        "DEPENDENCY_COMPATIBILITY",
        CheckStatus.NOT_RUN,
        "Compatibilidade resolvida e vulnerabilidades das dependências não foram testadas.",
    )
    for code, description in (
        ("BUILD", "Build não executado."),
        ("RUNTIME", "Aplicativo não executado."),
        ("AUTHORIZATION", "Login e autorização não testados."),
        ("DEPLOYMENT", "Publicação e contas externas não consultadas."),
    ):
        a.check(code, CheckStatus.NOT_RUN, description)
    supported = _profile_supported(stack.framework, manifest)
    compatibility = Compatibility.SUPPORTED
    if not supported:
        compatibility = Compatibility.UNSUPPORTED
    elif any(
        c.status == CheckStatus.FAIL
        or (c.status == CheckStatus.UNKNOWN and c.code not in {"SECRET_SCAN", "FUNCTIONS_RUNTIME"})
        for c in a.checks
    ):
        compatibility = Compatibility.INCONCLUSIVE
    actions = [
        "Revisar achados e cobertura antes de propor alterações.",
        "Executar build e testes somente em um módulo futuro, com isolamento e autorização.",
    ]
    if stack.framework == "static_vercel":
        actions.insert(
            0, "Manter a arquitetura atual enquanto não houver benefício concreto para migrar."
        )
    elif stack.framework == "vite" and supported:
        actions.insert(
            0,
            "Manter Vite + React; ajustes de publicação são propostos como diff para aprovação.",
        )
        if "supabase" in stack.integrations_detected:
            actions.insert(1, "Verificar RLS de todas as tabelas acessadas pelo navegador.")
    if any(c.code == "RUNTIME_SECRETS_CONFIGURED" for c in a.checks):
        actions.append(_SECRETS_ACTION)
    return InspectionResult(
        inspection_id=str(uuid4()),
        source_fingerprint=snapshot.fingerprint,
        coverage=Coverage(
            complete=snapshot.complete,
            files_analyzed=len(snapshot.files),
            paths_observed=len(snapshot.observed_paths),
            bytes_read=snapshot.bytes_read,
            skipped=snapshot.skipped,
        ),
        stack=stack,
        architecture=_architecture(stack.framework, supported),
        compatibility=compatibility,
        checks=a.checks,
        findings=a.findings,
        environment=environment,
        next_actions=actions,
        limitations=list(_LIMITATIONS),
    )


def inspect_project(project_path: str, allowed_root: Path) -> InspectionResponse:
    """Return bounded evidence, or a fixed safe error. Never execute project code."""
    if not isinstance(project_path, str) or not project_path or len(project_path) > 4096:
        return InspectionResponse(
            outcome="ERROR",
            error=InspectionError(
                code="INVALID_INPUT", message="Informe um caminho de projeto válido."
            ),
        )
    try:
        snapshot = ProjectReader(allowed_root).read(project_path)
        limited = any(reason.endswith("_limit") for reason in snapshot.skipped)
        if "package.json" not in snapshot.files and (
            "package.json" in snapshot.observed_paths or limited
        ):
            return InspectionResponse(
                outcome="ERROR",
                error=InspectionError(
                    code="READ_LIMIT_EXCEEDED" if limited else "IO_ERROR",
                    message="O manifesto não pôde ser lido dentro da política de inspeção.",
                ),
            )
        return InspectionResponse(outcome="SUCCESS", result=_assess(snapshot))
    except ReaderError as exc:
        return InspectionResponse(
            outcome="ERROR",
            error=InspectionError.model_validate(
                {
                    "code": exc.code,
                    "message": str(exc),
                }
            ),
        )
    except (ValueError, RecursionError):
        return InspectionResponse(
            outcome="ERROR",
            error=InspectionError(
                code="INVALID_MANIFEST",
                message="Manifesto ausente, inválido ou fora do formato aceito.",
            ),
        )
    except Exception:
        return InspectionResponse(
            outcome="ERROR",
            error=InspectionError(
                code="INTERNAL_ERROR",
                message="Não foi possível concluir a inspeção; nenhum código executado.",
            ),
        )
