# Gerado por scripts/build_plugin.py no repositório do agente. Não editar aqui.
"""Deterministic presentation of one validated, independent inspection result."""

from unicodedata import category

from publicador_core.models import (
    CheckStatus,
    Compatibility,
    EnvReference,
    InspectionResponse,
    InspectionResult,
    Severity,
)
from publicador_core.report_models import (
    ReportCheck,
    ReportDocument,
    ReportEnvironmentItem,
    ReportFinding,
    ReportMode,
)

_RUNTIME_CHECKS = {"BUILD", "RUNTIME", "AUTHORIZATION", "DEPLOYMENT", "DEPENDENCY_COMPATIBILITY"}
_STATUS_LABELS = {
    CheckStatus.PASS: "Atendido na análise dos arquivos",
    CheckStatus.FAIL: "Precisa de revisão",
    CheckStatus.UNKNOWN: "Inconclusivo",
    CheckStatus.NOT_RUN: "Não executado",
    CheckStatus.NOT_APPLICABLE: "Não se aplica",
}
_SEVERITY_LABELS = {Severity.HIGH: "Alta", Severity.MEDIUM: "Média", Severity.LOW: "Baixa"}
_CHECK_LABELS = {
    "READ_COVERAGE": "Cobertura da leitura",
    "SINGLE_PROJECT": "Organização do projeto",
    "PACKAGE_MANAGER_DECLARATIONS": "Escolha da ferramenta de instalação",
    "DEPENDENCY_LOCK": "Repetir a instalação",
    "VERCEL_CONFIG": "Arquivos de configuração da publicação",
    "DEPLOYMENT_OVERRIDES": "Configurações personalizadas de publicação",
    "FRAMEWORK_PROFILE": "Estrutura do aplicativo",
    "PACKAGE_MANAGER": "Instalação dos pacotes",
    "NEXT_TYPESCRIPT_DEPENDENCIES": "Pacotes necessários",
    "TYPESCRIPT_CONFIG": "Arquivos de configuração da linguagem",
    "NEXT_ENTRYPOINT": "Entrada das páginas",
    "BUILD_CONFIGURATION": "Instruções de preparação para publicação",
    "STATIC_ENTRYPOINT": "Páginas e serviços do aplicativo",
    "FUNCTIONS_RUNTIME": "Funcionamento dos serviços",
    "VITE_REACT_DEPENDENCIES": "Pacotes necessários",
    "VITE_ENTRYPOINT": "Página inicial do aplicativo",
    "SPA_ROUTING": "Endereços das páginas internas",
    "PUBLIC_ENV_NAMES": "Configurações visíveis no navegador",
    "SUPABASE_RLS": "Proteção dos dados no Supabase",
    "SECRET_SCAN": "Senhas ou chaves de acesso no código",
    "RUNTIME_ENV_INVENTORY": "Configurações que o aplicativo espera",
    "RUNTIME_SECRETS_CONFIGURED": "Chaves de acesso guardadas no provedor",
    "DEPENDENCY_COMPATIBILITY": "Compatibilidade e riscos dos pacotes",
    "BUILD": "Preparação do aplicativo para publicação",
    "RUNTIME": "Funcionamento do aplicativo",
    "AUTHORIZATION": "Login e permissões",
    "DEPLOYMENT": "Publicação",
}
# Entries describe observed checks, never an inferred approval of runtime or safety.
_SIMPLE_MESSAGES = {
    ("READ_COVERAGE", CheckStatus.PASS): "A leitura foi concluída dentro dos limites definidos.",
    ("READ_COVERAGE", CheckStatus.UNKNOWN): (
        "A leitura ficou incompleta. Consulte os limites e arquivos excluídos na cobertura."
    ),
    ("SINGLE_PROJECT", CheckStatus.PASS): (
        "A configuração não declara vários projetos reunidos no mesmo conjunto."
    ),
    ("SINGLE_PROJECT", CheckStatus.UNKNOWN): (
        "A configuração reúne vários projetos no mesmo conjunto. "
        "Essa organização precisa de avaliação própria."
    ),
    ("PACKAGE_MANAGER_DECLARATIONS", CheckStatus.UNKNOWN): (
        "Os arquivos indicam ferramentas diferentes para instalar os pacotes."
    ),
    ("DEPENDENCY_LOCK", CheckStatus.PASS): (
        "Os arquivos que listam os pacotes e registram a instalação estão de acordo. "
        "Nenhum pacote foi instalado nesta análise."
    ),
    ("DEPENDENCY_LOCK", CheckStatus.FAIL): (
        "Os arquivos que listam os pacotes e registram a instalação não estão de acordo."
    ),
    ("DEPENDENCY_LOCK", CheckStatus.UNKNOWN): (
        "Não foi possível confirmar o registro necessário para repetir a instalação "
        "com os mesmos pacotes."
    ),
    ("DEPENDENCY_LOCK", CheckStatus.NOT_APPLICABLE): "Não há pacotes adicionais declarados.",
    ("VERCEL_CONFIG", CheckStatus.PASS): (
        "O arquivo de configuração pôde ser lido. A validação na Vercel está pendente."
    ),
    ("VERCEL_CONFIG", CheckStatus.FAIL): (
        "A configuração da Vercel é inválida ou não pôde ser avaliada e precisa de revisão."
    ),
    ("VERCEL_CONFIG", CheckStatus.NOT_APPLICABLE): (
        "Não há arquivo de configuração da Vercel. As configurações automáticas e do painel "
        "não foram avaliadas."
    ),
    ("DEPLOYMENT_OVERRIDES", CheckStatus.UNKNOWN): (
        "O projeto personaliza como o aplicativo é preparado ou publicado. "
        "Essas opções precisam de teste."
    ),
    ("FRAMEWORK_PROFILE", CheckStatus.PASS): "A estrutura pertence a um dos perfis desta versão.",
    ("FRAMEWORK_PROFILE", CheckStatus.FAIL): (
        "A estrutura está fora dos perfis desta versão e exige avaliação própria."
    ),
    ("NEXT_TYPESCRIPT_DEPENDENCIES", CheckStatus.PASS): (
        "Os pacotes básicos esperados para este tipo de aplicativo estão declarados."
    ),
    ("NEXT_TYPESCRIPT_DEPENDENCIES", CheckStatus.FAIL): (
        "Faltam pacotes básicos esperados para este tipo de aplicativo."
    ),
    ("PACKAGE_MANAGER", CheckStatus.PASS): (
        "A forma de instalar os pacotes corresponde ao perfil analisado. "
        "Nenhuma instalação foi realizada."
    ),
    ("PACKAGE_MANAGER", CheckStatus.UNKNOWN): (
        "A forma de instalar os pacotes precisa de avaliação para este perfil."
    ),
    ("TYPESCRIPT_CONFIG", CheckStatus.PASS): (
        "O arquivo de configuração da linguagem está presente. O código não foi conferido "
        "pela ferramenta da linguagem."
    ),
    ("TYPESCRIPT_CONFIG", CheckStatus.FAIL): (
        "Não foi encontrado o arquivo de configuração da linguagem esperado para este perfil."
    ),
    ("TYPESCRIPT_CONFIG", CheckStatus.UNKNOWN): (
        "A configuração da linguagem precisa de avaliação. O código não foi conferido "
        "pela ferramenta da linguagem."
    ),
    ("NEXT_ENTRYPOINT", CheckStatus.PASS): (
        "Os arquivos de entrada das páginas seguem uma organização reconhecida."
    ),
    ("NEXT_ENTRYPOINT", CheckStatus.UNKNOWN): (
        "Não foi reconhecida a organização esperada para a entrada das páginas. "
        "Outros formatos precisam de avaliação."
    ),
    ("BUILD_CONFIGURATION", CheckStatus.PASS): (
        "Há uma instrução padrão para preparar o aplicativo para publicação. Ela não foi executada."
    ),
    ("BUILD_CONFIGURATION", CheckStatus.FAIL): (
        "A instrução para preparar o aplicativo para publicação precisa de revisão."
    ),
    ("BUILD_CONFIGURATION", CheckStatus.UNKNOWN): (
        "A preparação dos arquivos para publicação precisa de revisão e não foi executada."
    ),
    ("STATIC_ENTRYPOINT", CheckStatus.PASS): (
        "Foram observados arquivos de páginas e serviços separados para atender "
        "às suas solicitações."
    ),
    ("FUNCTIONS_RUNTIME", CheckStatus.UNKNOWN): (
        "Há arquivos dos serviços do aplicativo. Sua definição e seu funcionamento "
        "não foram validados."
    ),
    ("VITE_REACT_DEPENDENCIES", CheckStatus.PASS): (
        "Os pacotes básicos esperados para este tipo de aplicativo estão declarados."
    ),
    ("VITE_ENTRYPOINT", CheckStatus.PASS): (
        "A página inicial do aplicativo está no lugar esperado para este perfil."
    ),
    ("VITE_ENTRYPOINT", CheckStatus.UNKNOWN): (
        "A página inicial do aplicativo não está no lugar esperado e precisa de avaliação."
    ),
    ("SPA_ROUTING", CheckStatus.PASS): (
        "Há instrução para abrir as páginas internas por link direto. "
        "Isso ainda não foi testado na publicação."
    ),
    ("SPA_ROUTING", CheckStatus.FAIL): (
        "Abrir uma página interna por link direto ou recarregá-la mostraria uma página "
        "de erro depois de publicado."
    ),
    ("SPA_ROUTING", CheckStatus.UNKNOWN): (
        "A forma de abrir as páginas internas por link direto precisa de avaliação."
    ),
    ("SPA_ROUTING", CheckStatus.NOT_APPLICABLE): (
        "O aplicativo não usa páginas internas com endereço próprio."
    ),
    ("PUBLIC_ENV_NAMES", CheckStatus.PASS): (
        "Nenhuma configuração visível no navegador tem nome de senha ou chave de acesso. "
        "Isso não comprova segurança."
    ),
    ("PUBLIC_ENV_NAMES", CheckStatus.FAIL): (
        "Uma configuração com nome de senha ou chave de acesso ficaria visível para "
        "qualquer pessoa no navegador."
    ),
    ("RUNTIME_ENV_INVENTORY", CheckStatus.PASS): (
        "As configurações que o aplicativo lê foram listadas pelo nome. Nenhum valor foi lido."
    ),
    ("RUNTIME_ENV_INVENTORY", CheckStatus.NOT_APPLICABLE): (
        "O código lido não usa configurações externas."
    ),
    ("RUNTIME_SECRETS_CONFIGURED", CheckStatus.NOT_RUN): (
        "O aplicativo precisa de chaves de acesso guardadas no provedor. Elas ainda não foram "
        "conferidas e nunca devem ser coladas no chat."
    ),
    ("SUPABASE_RLS", CheckStatus.NOT_RUN): (
        "O aplicativo acessa os dados direto do navegador. A proteção de cada tabela não foi "
        "verificada e é obrigatória antes da publicação."
    ),
    ("SECRET_SCAN", CheckStatus.UNKNOWN): (
        "Não apareceram padrões conhecidos nos arquivos lidos. Isso não comprova ausência "
        "de senhas ou chaves de acesso, nem comprova segurança."
    ),
    ("SECRET_SCAN", CheckStatus.FAIL): (
        "Há sinais de senhas ou chaves de acesso no código. Revise-os em local seguro."
    ),
    ("DEPENDENCY_COMPATIBILITY", CheckStatus.NOT_RUN): (
        "Não foi testado se os pacotes funcionam juntos nem se apresentam falhas de segurança."
    ),
    ("BUILD", CheckStatus.NOT_RUN): (
        "A preparação do aplicativo para publicação não foi executada nesta análise."
    ),
    ("RUNTIME", CheckStatus.NOT_RUN): "O aplicativo não foi executado nesta inspeção.",
    ("AUTHORIZATION", CheckStatus.NOT_RUN): "Login e permissões de acesso não foram testados.",
    ("DEPLOYMENT", CheckStatus.NOT_RUN): "A publicação e as contas externas não foram consultadas.",
}
_SIMPLE_FINDINGS = {
    "POTENTIAL_SECRET": (
        "Pode haver uma senha ou chave de acesso no código. Seu valor foi omitido.",
        "Revise em local seguro. Se for real, invalide o acesso antigo e guarde o novo valor "
        "na configuração protegida do servidor.",
    ),
    "MISSING_NPM_LOCK": (
        "Ainda não foi possível confirmar que a instalação pode ser repetida "
        "com os mesmos pacotes.",
        "Revise e salve o arquivo que registra as versões dos pacotes junto ao projeto antes "
        "de preparar o aplicativo para publicação em um ambiente separado.",
    ),
    "INVALID_VERCEL_CONFIG": (
        "A configuração de publicação precisa de revisão.",
        "Revise as opções e teste a preparação para publicação em um ambiente separado.",
    ),
    "SPA_REWRITE_MISSING": (
        "Depois de publicado, abrir uma página interna por link direto ou recarregá-la "
        "mostraria uma página de erro.",
        "A correção é um pequeno ajuste de configuração, apresentado para sua aprovação "
        "antes da publicação.",
    ),
    "SPA_REWRITE_MAY_CAPTURE_API": (
        "A instrução que abre as páginas internas pode atrapalhar os serviços do aplicativo.",
        "A correção é um ajuste de configuração, apresentado para sua aprovação e conferido "
        "em uma versão de teste.",
    ),
    "PUBLIC_ENV_SECRET_NAME": (
        "Uma configuração com nome de senha ou chave de acesso ficaria visível no navegador. "
        "Seu nome e valor foram omitidos.",
        "Mova esse acesso para um serviço do aplicativo e, se for real, troque a chave.",
    ),
    "ENV_DESTINATION_REVIEW": (
        "Uma configuração é lida em um lugar onde não está claro onde o valor deve ficar.",
        "Confirme onde essa configuração deve ser guardada antes da publicação.",
    ),
}
_ENV_KIND_LABELS = {
    "secret": "Chave de acesso",
    "config": "Configuração",
    "platform_provided": "Automática",
}
_ENV_DESTINATION_LABELS = {
    "vercel_public": "Vercel, configuração pública",
    "vercel_server": "Vercel, variável protegida do servidor",
    "supabase_function_secret": "Supabase, segredo das funções",
    "platform": "Fornecida pelo Supabase",
    "review": "Precisa de revisão",
}


def _env_note(reference: EnvReference) -> str:
    if reference.kind == "platform_provided":
        return "O Supabase fornece esse valor às funções; não precisa configurar."
    if reference.destination == "review":
        if reference.kind == "secret":
            return "Chave de acesso não pode ficar visível no navegador; mova para o servidor."
        return "Confirme onde esse valor deve ficar antes da publicação."
    if reference.kind == "secret":
        return "Guarde no provedor indicado, fora do código e do chat. O agente confere só o nome."
    if reference.exposure == "public":
        return "Valor público: qualquer pessoa pode vê-lo no navegador."
    return "Configuração do servidor, guardada no painel do provedor."


def _omitted_notice(count: int) -> str:
    return (
        f"{count} configuração(ões) visível(is) no navegador com nome de chave de acesso "
        "ficou(aram) fora da lista; veja os achados."
    )


def _environment_items(result: InspectionResult) -> list[ReportEnvironmentItem]:
    return [
        ReportEnvironmentItem(
            name=reference.name,
            kind_label=_ENV_KIND_LABELS[reference.kind],
            destination_label=_ENV_DESTINATION_LABELS[reference.destination],
            simple_note=_env_note(reference),
            technical_label=(
                f"{reference.exposure} · {reference.kind} · {reference.runtime} · "
                f"{reference.destination} · {reference.provider}"
            ),
            evidence=reference.evidence,
        )
        for reference in result.environment.references
    ]


_SIMPLE_ITEMS = {
    "Revisar achados e cobertura antes de propor alterações.": (
        "Revise os achados e o alcance da análise antes de qualquer ajuste."
    ),
    "Executar build e testes somente em um módulo futuro, com isolamento e autorização.": (
        "A preparação para publicação e os testes do aplicativo ficam para uma etapa posterior, "
        "em ambiente separado e com sua autorização."
    ),
    "Manter a arquitetura atual enquanto não houver benefício concreto para migrar.": (
        "Manter o formato atual do aplicativo enquanto não houver benefício concreto em mudar."
    ),
    "Manter Vite + React; ajustes de publicação são propostos como diff para aprovação.": (
        "Manter o formato atual do aplicativo. Os ajustes para publicar são apresentados para "
        "sua aprovação antes de qualquer mudança."
    ),
    "Verificar RLS de todas as tabelas acessadas pelo navegador.": (
        "Conferir a proteção de cada tabela de dados acessada pelo aplicativo."
    ),
    "Inspeção estática: nenhum script, configuração executável ou dependência foi executado.": (
        "Analisamos somente os arquivos; nada do projeto foi executado."
    ),
    "Build, tipos, login, persistência, autorização, deploy e acesso ao app não foram testados.": (
        "A preparação para publicação, o login, o salvamento dos dados, as permissões e a "
        "publicação não foram testados."
    ),
    "Versões e configurações declaradas não comprovam compatibilidade real das dependências.": (
        "As versões dos pacotes indicadas nos arquivos não garantem que eles funcionem juntos."
    ),
    "Detecção de segredos é heurística, pode gerar falsos positivos e não cobre todo segredo.": (
        "A busca por senhas e chaves de acesso é aproximada: pode apontar casos que não são "
        "reais e não encontra todos."
    ),
    "Ausência de achados não comprova segurança; cobertura exclui arquivos e valores protegidos.": (
        "Não ter achados não comprova segurança. Alguns arquivos e valores protegidos ficam "
        "fora da leitura."
    ),
    "A avaliação usa estrutura observada; os requisitos completos do produto são desconhecidos.": (
        "A análise considera o que está nos arquivos; os objetivos completos do aplicativo não "
        "são conhecidos."
    ),
    "O inventário de configurações cobre acessos literais (import.meta.env, process.env, "
    "Deno.env.get); acessos dinâmicos ou desestruturados não são listados.": (
        "A lista de configurações pode estar incompleta quando o código monta os nomes de "
        "forma indireta."
    ),
    "Gravar cada segredo de servidor no destino indicado pelo proprietário, fora do chat, "
    "e conferir depois somente pelo nome.": (
        "Guardar cada chave de acesso no provedor indicado, sem colar no chat. O agente "
        "confere depois apenas se ela existe, sem ver o valor."
    ),
}
_SCOPE_NOTICE = (
    "Analisamos somente os arquivos. A preparação para publicação, o funcionamento, o login, "
    "as permissões, a compatibilidade real dos pacotes e a publicação não foram testados. "
    "Este relatório não aprova segurança "
    "ou uso em produção."
)


class ReportError(ValueError):
    """Safe public error; never include a validation error or untrusted input."""

    def __init__(self) -> None:
        super().__init__("Não foi possível apresentar o resultado de inspeção informado.")


def _validate_semantics(result: InspectionResult) -> None:
    codes = [check.code for check in result.checks]
    if len(codes) != len(set(codes)):
        raise ReportError()
    checks = {check.code: check for check in result.checks}
    if not (_RUNTIME_CHECKS | {"READ_COVERAGE", "SECRET_SCAN"}).issubset(checks) or any(
        checks[code].status != CheckStatus.NOT_RUN for code in _RUNTIME_CHECKS
    ):
        raise ReportError()
    coverage = result.coverage
    if (
        coverage.files_analyzed > coverage.paths_observed
        or any(count < 0 for count in coverage.skipped.values())
        or checks["READ_COVERAGE"].status
        != (CheckStatus.PASS if coverage.complete else CheckStatus.UNKNOWN)
    ):
        raise ReportError()
    potential_secret = any(finding.code == "POTENTIAL_SECRET" for finding in result.findings)
    if checks["SECRET_SCAN"].status != (
        CheckStatus.FAIL if potential_secret else CheckStatus.UNKNOWN
    ):
        raise ReportError()
    if (
        result.architecture.recommendation == "KEEP_CURRENT"
        and result.architecture.migration_to_nextjs_required is True
    ):
        raise ReportError()
    if result.compatibility == Compatibility.SUPPORTED and (
        result.stack.framework not in {"nextjs", "static_vercel", "vite"}
        or (
            result.stack.framework == "vite"
            and (
                "VITE_REACT_DEPENDENCIES" not in checks
                or checks["VITE_REACT_DEPENDENCIES"].status != CheckStatus.PASS
            )
        )
        or not result.coverage.complete
        or any(check.status == CheckStatus.FAIL for check in result.checks)
        or any(
            check.status == CheckStatus.UNKNOWN
            and check.code not in {"SECRET_SCAN", "FUNCTIONS_RUNTIME"}
            for check in result.checks
        )
    ):
        raise ReportError()


def _coverage_notice(result: InspectionResult) -> str:
    coverage = result.coverage
    state = "completa dentro da política" if coverage.complete else "incompleta"
    return (
        f"Cobertura {state}: {coverage.files_analyzed} arquivos analisados, "
        f"{coverage.paths_observed} caminhos observados e {coverage.bytes_read} bytes lidos. "
        "As exclusões da política continuam válidas; valores de .env e credenciais são excluídos."
    )


def build_report(
    response: InspectionResponse, title: str = "Aplicativo analisado"
) -> ReportDocument:
    """Revalidate and copy the source, then derive every presentation from that copy."""
    if (
        not isinstance(title, str)
        or not title.strip()
        or len(title) > 120
        or any(category(char).startswith("C") for char in title)
    ):
        raise ReportError()
    try:
        source = InspectionResponse.model_validate(response.model_dump(warnings="error"))
    except (ValueError, TypeError, AttributeError):
        raise ReportError() from None
    counts = dict.fromkeys(CheckStatus, 0)
    if source.result is None:
        assert source.error is not None
        return ReportDocument(
            title=title,
            source=source,
            headline="A inspeção não foi concluída",
            summary="Não há diagnóstico do projeto para apresentar.",
            compatibility_label="Não avaliada",
            framework_label="Não identificado",
            architecture_heading="Arquitetura não avaliada",
            architecture_summary="Não há evidência suficiente para recomendar uma arquitetura.",
            scope_notice=_SCOPE_NOTICE,
            coverage_notice="Cobertura indisponível: a inspeção não produziu um resultado.",
            counts=counts,
            checks=[],
            findings=[],
            next_actions=["Revise o erro informado antes de solicitar uma nova inspeção."],
            limitations=["Nenhuma conclusão de compatibilidade pode ser extraída deste erro."],
            simple_next_actions=["Revise o erro informado antes de solicitar uma nova inspeção."],
            simple_limitations=[
                "Nenhuma conclusão de compatibilidade pode ser extraída deste erro."
            ],
            error_message=source.error.message,
        )
    result = source.result
    _validate_semantics(result)
    compatibility_labels = {
        Compatibility.SUPPORTED: "Compatível na inspeção estática",
        Compatibility.INCONCLUSIVE: "Compatibilidade inconclusiva",
        Compatibility.UNSUPPORTED: "Fora dos perfis desta versão",
    }
    summaries = {
        Compatibility.SUPPORTED: (
            "As verificações estáticas atendem ao perfil reconhecido, dentro da cobertura. "
            "A validação do aplicativo em execução continua pendente."
        ),
        Compatibility.INCONCLUSIVE: (
            "Há informação ou verificação pendente. Isso não significa que a arquitetura "
            "seja inválida."
        ),
        Compatibility.UNSUPPORTED: (
            "O projeto exige avaliação própria. Estar fora dos perfis desta versão não "
            "comprova incompatibilidade com a Vercel e não determina migração para Next.js."
        ),
    }
    architecture = result.architecture
    keep_current = architecture.recommendation == "KEEP_CURRENT"
    checks = []
    for check in result.checks:
        counts[check.status] += 1
        checks.append(
            ReportCheck(
                code=check.code,
                status=check.status,
                status_label=_STATUS_LABELS[check.status],
                label=_CHECK_LABELS.get(check.code, check.code),
                simple_message=_SIMPLE_MESSAGES.get((check.code, check.status), check.message),
                technical_message=check.message,
            )
        )
    findings = []
    for finding in result.findings:
        simple_message, recommendation = _SIMPLE_FINDINGS.get(
            finding.code, (finding.message, finding.recommendation)
        )
        findings.append(
            ReportFinding(
                code=finding.code,
                severity=finding.severity,
                severity_label=_SEVERITY_LABELS[finding.severity],
                simple_message=simple_message,
                technical_message=finding.message,
                simple_recommendation=recommendation,
                technical_recommendation=finding.recommendation,
                evidence=finding.evidence,
            )
        )
    return ReportDocument(
        title=title,
        source=source,
        headline=compatibility_labels[result.compatibility],
        summary=summaries[result.compatibility],
        compatibility_label=compatibility_labels[result.compatibility],
        framework_label={
            "nextjs": "Next.js",
            "static_vercel": "Páginas estáticas com Vercel Functions",
            "vite": "Vite",
            "unknown": "Não identificado",
        }[result.stack.framework],
        architecture_heading=(
            "Manter a arquitetura atual" if keep_current else "Arquitetura requer avaliação própria"
        ),
        architecture_summary=(
            "A estrutura observada não justifica uma migração obrigatória para Next.js. "
            "O funcionamento do projeto não foi verificado."
            if architecture.migration_to_nextjs_required is False
            else "A avaliação registra necessidade de migração para Next.js; os motivos precisam "
            "ser revisados antes de qualquer alteração. O funcionamento não foi verificado."
            if architecture.migration_to_nextjs_required is True
            else "Os requisitos e a estrutura precisam de avaliação antes de recomendar mudanças."
        ),
        scope_notice=_SCOPE_NOTICE,
        coverage_notice=_coverage_notice(result),
        counts=counts,
        checks=checks,
        findings=findings,
        environment=_environment_items(result),
        environment_public_secrets_omitted=result.environment.public_secret_names_omitted,
        environment_truncated=result.environment.truncated,
        next_actions=list(result.next_actions),
        limitations=list(result.limitations),
        simple_next_actions=[_SIMPLE_ITEMS.get(item, item) for item in result.next_actions],
        simple_limitations=[_SIMPLE_ITEMS.get(item, item) for item in result.limitations],
    )


def _technical_facts(result: InspectionResult) -> list[str]:
    stack = result.stack
    architecture = result.architecture
    lines = [
        "Detalhes técnicos",
        f"Schema: {result.schema_version}; regras: {result.ruleset_version}; "
        f"escopo: {result.scope}",
        f"Compatibilidade: {result.compatibility}",
        f"Framework: {stack.framework}; linguagem: {stack.language}",
        f"Frontend: {stack.frontend_language}; backend: {stack.backend_language}",
        f"Gerenciador de pacotes: {stack.package_manager}",
        f"Next.js declarado: {stack.next_version_declared or 'não declarado'}",
        f"Node.js declarado: {stack.node_version_declared or 'não declarado'}",
        "Integrações detectadas: " + (", ".join(stack.integrations_detected) or "nenhuma"),
        "Dependências declaradas (não instaladas/testadas):",
    ]
    lines.extend(
        f"- {dependency.name}: {dependency.declared_version} ({dependency.section})"
        for dependency in stack.dependencies
    )
    if not stack.dependencies:
        lines.append("- Nenhuma declarada.")
    lines.extend(
        [
            f"Recomendação de arquitetura: {architecture.recommendation}",
            f"Padrão suportado pela Vercel: {architecture.pattern_supported_by_vercel}",
            f"Migração Next.js obrigatória: {architecture.migration_to_nextjs_required}",
            f"Runtime verificado: {architecture.runtime_verified}",
            "Motivos da avaliação:",
            *[f"- {reason}" for reason in architecture.reasons],
            "Situações adequadas:",
            *[f"- {item}" for item in architecture.suitable_for],
            "Considerar Next.js quando:",
            *[f"- {item}" for item in architecture.consider_nextjs_when],
        ]
    )
    return lines


def render_text(report: ReportDocument, mode: ReportMode = "simple") -> str:
    """Render complete facts as plain text; no source string is executable markup."""
    if mode not in {"simple", "technical"}:
        raise ReportError()
    technical = mode == "technical"
    lines = [
        report.title,
        report.headline,
        report.summary,
        f"Perfil: {report.framework_label}",
        report.scope_notice,
        report.coverage_notice,
    ]
    result = report.source.result
    if result is not None:
        lines.extend(
            [
                f"Identificador da inspeção: {result.inspection_id}",
                report.architecture_heading,
                report.architecture_summary,
            ]
        )
        if technical:
            lines.extend(
                [
                    f"Fingerprint: {result.source_fingerprint}",
                    f"Escopo do fingerprint: {result.coverage.fingerprint_scope}",
                    "Exclusões da leitura (motivo: quantidade):",
                    *[
                        f"- {key}: {value}"
                        for key, value in sorted(result.coverage.skipped.items())
                    ],
                ]
            )
            if not result.coverage.skipped:
                lines.append("Nenhuma exclusão registrada.")
            lines.extend(_technical_facts(result))
        else:
            lines.append(
                "O modo técnico contém a identificação do conteúdo e os detalhes dos itens "
                "excluídos da leitura."
            )
    if report.source.error is not None:
        if technical:
            lines.append(f"Erro: {report.source.error.code}")
        lines.append(report.error_message or "")
    lines.append("Contagem de verificações (não é uma nota de segurança ou publicação):")
    for status in CheckStatus:
        lines.append(
            f"- {status}: {report.counts[status]} ({_STATUS_LABELS[status]})"
            if technical
            else f"- {_STATUS_LABELS[status]}: {report.counts[status]}"
        )
    lines.append("Verificações")
    if not report.checks:
        lines.append("Nenhuma verificação disponível.")
    for check in report.checks:
        label = (
            f"{check.label} [{check.code}] — {check.status} ({check.status_label})"
            if technical
            else f"{check.label} — {check.status_label}"
        )
        lines.append(f"- {label}")
        lines.append(check.technical_message if technical else check.simple_message)
    lines.append(f"Achados: {len(report.findings)}")
    if not report.findings:
        lines.append("Nenhum achado registrado; isso não comprova ausência de riscos.")
    for finding in report.findings:
        label = (
            f"{finding.code} — {finding.severity} ({finding.severity_label})"
            if technical
            else f"Prioridade: {finding.severity_label}"
        )
        lines.append(f"- {label}")
        lines.append(finding.technical_message if technical else finding.simple_message)
        lines.append(
            "Recomendação: "
            + (finding.technical_recommendation if technical else finding.simple_recommendation)
        )
        for evidence in finding.evidence:
            location = evidence.path + (f":{evidence.line}" if evidence.line is not None else "")
            lines.append(f"Evidência: {location}")
    if report.environment:
        lines.append(
            f"Configurações que o aplicativo espera: {len(report.environment)} "
            "(somente nomes; nenhum valor foi lido)"
        )
        for item in report.environment:
            lines.append(f"- {item.name} — {item.kind_label} — {item.destination_label}")
            if technical:
                lines.append(item.technical_label)
                lines.extend(
                    f"Evidência: {e.path}" + (f":{e.line}" if e.line is not None else "")
                    for e in item.evidence
                )
            else:
                lines.append(item.simple_note)
        if report.environment_truncated:
            lines.append("A lista atingiu o limite e está incompleta.")
    if report.environment_public_secrets_omitted:
        lines.append(_omitted_notice(report.environment_public_secrets_omitted))
    actions = report.next_actions if technical else report.simple_next_actions
    limitations = report.limitations if technical else report.simple_limitations
    lines.extend(["Próximos passos", *[f"- {item}" for item in actions]])
    lines.extend(["Limitações", *[f"- {item}" for item in limitations]])
    return "\n".join(lines) + "\n"
