# Criar o repositório para o usuário

Quem cria o repositório é o agente. O usuário aceita, no plano único, o nome, a conta e que ele
será **privado**. Não mandar o usuário criar repositório, descompactar arquivos ou usar git.
Explicar em uma linha: "é a pasta do seu app no GitHub, com o histórico de tudo o que muda".

**Em teste:** a criação pelo Claude Code no navegador ainda não foi confirmada em conta real por
este plugin. Se um caminho falhar, seguir para o próximo sem culpar o usuário.

## 1. Antes de criar

- Abrir o ZIP com o script e fazer o diagnóstico. **Chave encontrada no código não vai para o
  GitHub, nem em repositório privado:** retirar o valor da cópia, avisar em qual arquivo estava e
  orientar a revogar a chave.
- Conferir a conta conectada (`gh api user --jq .login`, ou a ferramenta de usuário do GitHub) e
  mostrá-la no plano. Se não houver GitHub conectado, pedir só a conexão, na tela oficial.
- Escolher um nome curto a partir do app: minúsculas, números e hífens, sem dados pessoais.
- Conferir se o nome está livre. Se já existir, propor outro; nunca reaproveitar nem apagar.

## 2. Criar, depois do aceite

No chat comum, usar o [conector](conector.md) para criar e enviar, e pular o resto desta página. No
Claude Code, usar o primeiro caminho disponível:

1. **Ferramenta do GitHub da sessão** (por exemplo `create_repository`), com `private` ligado e
   sem arquivos iniciais.
2. **Linha de comando:** `gh api user/repos -f name=NOME -F private=true`. Usar `gh api`, e não
   `gh repo create`: no navegador, o segundo é recusado.
3. **Um clique do usuário:** entregar o link com tudo preenchido e pedir só para apertar o botão
   verde de criar, sem mudar nada:
   `https://github.com/new?name=NOME&visibility=private`

Recusa por falta de permissão (403) leva ao caminho 3. **Nunca pedir token nem senha** para
contornar. Se a resposta for incerta, consultar se o repositório existe antes de repetir.

## 3. Conferir

Consultar o repositório criado: dono certo, `private` verdadeiro e vazio. Se estiver público, não
enviar nada e avisar.

Se a sessão não alcançar o repositório novo, adicioná-lo com a ferramenta da própria sessão (por
exemplo `add_repo`), com permissão de envio. Se ainda faltar acesso, o usuário autoriza o app do
Claude só para esse repositório: `https://github.com/apps/claude/installations/new`.

## 4. Primeiro envio

- Enviar os arquivos **como foram recebidos**, em um commit na `main`: "Projeto original, como
  recebido". Assim o pull request mostra só o que o agente mudou. Se um valor de chave foi
  retirado, dizer isso no commit, sem o valor.
- Conferir antes a lista de arquivos: sem `.env`, `node_modules` ou o próprio ZIP.
- É o **único** envio direto à `main`, e só com o repositório criado agora, vazio e sem
  hospedagem ligada. Se for recusado, criar a `main` com um README pela ferramenta do GitHub e
  mandar o projeto original em um pull request próprio.
- Daqui em diante, tudo por branch e pull request, e o merge é do usuário.

Fontes, conferir ao usar: [link preenchido](https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository),
[permissão para criar](https://docs.github.com/en/rest/authentication/permissions-required-for-github-apps),
[GitHub no Claude Code pelo navegador](https://code.claude.com/docs/en/cloud-environments).
