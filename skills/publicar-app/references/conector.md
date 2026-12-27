# Usar o conector Agente Publicador no chat comum

O conector entra no GitHub com a autorização do usuário. Ele cria o repositório, recebe o ZIP por um
link e abre pull requests. Não tem ferramenta para aprovar pull request nem para apagar repositório.

**Em teste:** ainda não confirmado em conta real.

## Ordem

0. Ler `consultar_guia`, temas `conector` e `jornada`, se ainda não leu. Os outros temas, quando chegar neles.
   É a versão mais nova destas instruções; se o usuário perguntar a versão, ela vem no `verificar_conexao`.
1. `verificar_conexao`. Se faltar liberar, mostrar o link que ela devolve e esperar. Orientar a marcar
   **Only select repositories** com um repositório sem importância: os que o agente criar entram sozinhos.
2. Perguntar em uma linha o que o app faz e se guarda dados ou tem login. Combinar o nome do
   repositório, que será **privado**, e esperar o aceite.
3. `criar_repositorio`. Se o nome estiver em uso, propor outro; nunca reaproveitar.
4. `gerar_link_envio`. Mostrar o link inteiro e pedir para abrir no mesmo aparelho em que está o ZIP. O
   link vale 30 minutos e serve para um envio. Se vencer, gerar outro.
5. Quando o usuário avisar, `listar_arquivos` e conferir se o projeto chegou.
6. Diagnosticar, explicar, combinar o plano único e só então propor os ajustes.
7. `propor_alteracoes` abre o pull request. Para corrigir, usar o mesmo número em `pull_request`.
8. `consultar_pull_request` mostra as conferências, a prévia e se o merge já aconteceu.

**Continuar em uma conversa nova:** pedir só o nome do repositório. `listar_arquivos` mostra o projeto, e
`consultar_pull_request` sem número lista os pull requests. Retomar do ponto em que parou, sem recriar nada.

Se o usuário já tem repositório, pular os passos 3 a 5. Se faltar acesso, ele libera esse repositório
no link do passo 1. O repositório precisa ser privado.

## Diagnóstico

- **ZIP anexado na conversa e execução de código ligada:** usar `abrir_zip.py` e `diagnostico.py`, como
  na jornada. O envio ao GitHub continua sendo pelo link: não copiar arquivos pela conversa.
- **Sem anexo:** ler com `ler_arquivos` o `package.json`, a configuração do Vite ou do Next.js, os
  arquivos que leem `import.meta.env` ou `process.env`, a pasta `api/`, o login e as regras do banco em
  `supabase/`. Dizer que foi uma leitura dos arquivos principais, não o diagnóstico completo.
- `CHAVE_REMOVIDA_PELO_PUBLICADOR` marca onde havia uma chave secreta. Avisar o usuário para
  revogar a chave no serviço dela e trocar o ponto por variável de ambiente.

## O que muda no chat

- **Conferência automática:** o conector não grava em `.github/workflows/`. O build é conferido na
  prévia da hospedagem, que aparece no pull request. Dizer que os testes do app não rodaram.
- **Hospedagem:** o agente liga a Vercel ou a Cloudflare ao repositório antes de pedir o merge, pelo
  conector oficial dela ([destinos e dados](destinos.md)). O usuário só abre dois links, o do conector e o
  da liberação no GitHub ([ligar um conector](ligar-conector.md)); o resto não é tarefa dele.
- **Números do repositório e da conta** que a hospedagem pede: `criar_repositorio` e
  `consultar_pull_request` devolvem em `numeros`.
- **Arquivos grandes** (como `package-lock.json`): não reescrever pela conversa. Escolher um ajuste que
  não dependa deles.

## Erros

| Código | O que fazer |
| --- | --- |
| `FALTA_LIBERAR` | Mostrar o link e esperar o usuário liberar |
| `GITHUB_DESCONECTADO` | Pedir para reconectar nas configurações de conectores do Claude |
| `REPOSITORIO_PUBLICO` | Parar e explicar que o envio só vai para repositório privado |
| `CHAVE_NO_CODIGO` | Trocar a chave por variável de ambiente e propor de novo |
| `GITHUB_RECUSOU` | O repositório mudou: consultar o estado antes de repetir |
| `GITHUB_LIMITE` ou `GITHUB_FORA` | Esperar alguns minutos e consultar antes de repetir |
