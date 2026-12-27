# Vários logins com Supabase Auth

"Vários logins" pode ser **várias pessoas**, **várias formas de entrar** ou as duas. O mesmo
projeto atende tudo. Perguntar só o que o app não mostrar: quem pode entrar e como.

**Em teste:** a configuração pelo merge, abaixo, segue a documentação oficial e ainda não foi
confirmada em conta real por este plugin. Dizer isso no plano e conferir o resultado no painel.

## 1. Quem pode entrar

| Situação | Configuração |
| --- | --- |
| Qualquer pessoa se cadastra | `enable_signup = true` |
| Só convidados (equipe, clientes escolhidos) | `enable_signup = false`; o usuário cadastra cada pessoa no painel, em Authentication → Users |

Na dúvida, só convidados. Com o cadastro fechado, só entra quem já existe, inclusive pelo Google.

## 2. Formas de entrar

| Forma | Precisa de email próprio de envio? | O que só o usuário faz |
| --- | --- | --- |
| Email e senha, só convidados | Só para "esqueci a senha" | Cadastrar as pessoas |
| Email e senha, cadastro aberto | Sim, para confirmar o email | Contratar ou ligar o envio |
| Link ou código por email | Sim | Contratar ou ligar o envio |
| Google | Não | Criar a credencial no Google (seção 5) |
| GitHub, Microsoft, Apple, Facebook | Não | Criar a credencial no provedor; conferir custo |

**O envio de email padrão do Supabase é só para teste:** 2 por hora, em todos os planos, e só
para emails da equipe do projeto. Outras pessoas não recebem nada. Avisar antes de escolher.
Um serviço de envio próprio (SMTP) resolve e costuma pedir domínio próprio.

Não desligar a confirmação de email para contornar o limite em cadastro aberto: alguém poderia
usar o email de outra pessoa. Não ligar login anônimo sem o usuário pedir.

**Recomendação para poucos cliques:** Google para várias pessoas; email e senha com convidados
quando nem todas têm Google. As duas podem ficar ligadas juntas.

## 3. A mesma pessoa por dois caminhos

O Supabase junta em um só usuário as entradas com o mesmo email. Por isso:

- guardar dados por `auth.uid()`, nunca pelo texto do email ou pelo nome do provedor;
- emails diferentes são usuários diferentes; não juntar por conta própria;
- testar: entrar com senha, sair, entrar com Google no mesmo email e ver os mesmos dados.

## 4. Configurar pelo merge

O Supabase pode ler `supabase/` do repositório e aplicar as tabelas e o login a cada merge na
`main`, em qualquer plano. Assim o agente configura e o merge do usuário aprova, sem token.

O usuário liga uma vez, no painel do projeto Supabase: Project Settings → Integrations →
GitHub → autorizar → escolher o repositório → pasta `.` → branch de produção `main` → ligar
**Deploy to production** → Enable integration. Deixar "Automatic branching" desligado: é pago.

O agente grava `supabase/config.toml` no pull request. O login só chega à produção se houver uma
entrada `remotes` com o identificador do projeto; sem ela, é ignorado em silêncio:

```toml
[remotes.producao]
project_id = "IDENTIFICADOR_DO_PROJETO"

[remotes.producao.auth]
site_url = "https://ENDERECO_PUBLICADO"
additional_redirect_urls = ["https://ENDERECO_PUBLICADO/"]
enable_signup = false
enable_anonymous_sign_ins = false
jwt_expiry = 3600

[remotes.producao.auth.email]
enable_signup = true
enable_confirmations = true

[remotes.producao.auth.external.google]
enabled = true
client_id = "IDENTIFICADOR_DO_CLIENTE_GOOGLE"
secret = "env(GOOGLE_CLIENT_SECRET)"
```

- Trocar todos os textos em maiúsculas; retirar o bloco do Google se não for usado.
- `additional_redirect_urls`: endereços exatos que o app usa como retorno, sem curingas em
  produção. Prévia da hospedagem não entra: login na prévia usa a produção.
- **Projeto que já existe:** o que não está no arquivo pode voltar ao padrão. Antes do pull
  request, comparar com o painel cada tela de Authentication (e API, se usada) e declarar no
  arquivo tudo o que estiver diferente do padrão. Se não der para comparar, usar o painel.
- O endereço publicado só é certo depois da primeira publicação. Se ele mudar, abrir um
  segundo pull request pequeno e avisar no plano que haverá dois merges.
- Escolher um caminho só para as tabelas: com a integração ligada, não aplicar as mesmas
  migrações pelo conector.

Depois do merge, conferir o resultado da integração no commit do GitHub e, no painel, os
valores de URL Configuration e Sign In / Providers. Não concluir pelo merge.

**Sem a integração:** guiar pelo painel, em Authentication → URL Configuration e Sign In /
Providers. O conector oficial do Supabase não tem ferramenta para o login. Não pedir token de
acesso da conta para contornar.

## 5. Google, passo a passo do usuário

É o único trecho longo, uma vez por app. Dar os valores prontos para copiar:

1. Em console.cloud.google.com, criar um projeto e abrir **Google Auth Platform**.
2. Branding: nome do app e email de contato. Audience: externo. Só os dados básicos (`openid`,
   email e perfil); pedir mais pode exigir revisão do Google.
3. Clients → criar → **Web application**. Origem: o endereço publicado. Retorno: o endereço que
   o painel do Supabase mostra em Sign In / Providers → Google.
4. Copiar o **Client ID** para o agente: não é segredo.
5. Colar o **Client Secret** no painel do Supabase, em Edge Functions → Secrets, com o nome
   `GOOGLE_CLIENT_SECRET`, **antes** do merge. Nunca na conversa nem no repositório.
6. Em Audience, publicar o app; em modo de teste só entram as pessoas listadas.

No app: `signInWithOAuth({ provider: 'google', options: { redirectTo } })`, com `redirectTo`
igual a um endereço permitido. Endereço fora da lista leva, sem erro, ao Site URL.

## 6. O que cada pessoa pode ver

Entrar não é ter permissão. Ligar RLS em toda tabela e escrever a regra no pull request:

- **Cada um vê o seu:** coluna `user_id` e regra `(select auth.uid()) = user_id`, com `using`
  para ler, alterar e apagar e `with check` para criar e alterar.
- **Equipe com papéis:** tabela de membros que só o administrador altera. Não guardar papel em
  `user_metadata`: a própria pessoa consegue mudar.
- Função no servidor (`api/`) confere o usuário no servidor em toda chamada. Tela escondida no
  navegador não protege dados.
- App feito para um dono só (email fixo no código ou em variável) precisa mudar **no servidor e
  nos dados** antes de aceitar mais gente. Dizer isso no plano; não basta liberar o login.

## 7. Conferir

- cada forma ligada entra, recarrega e continua conectada; as desligadas não aparecem;
- duas pessoas de teste não veem os dados uma da outra;
- com convite, um email não cadastrado é recusado, também pelo Google;
- "sair" encerra só a conta atual e limpa a tela antes da próxima pessoa entrar;
- a sessão segue [login e sessões](login-e-sessoes.md).

Fontes, conferir ao usar: [integração com o GitHub](https://supabase.com/docs/guides/deployment/branching/github-integration),
[configuração por ambiente](https://supabase.com/docs/guides/deployment/branching/configuration),
[envio de email](https://supabase.com/docs/guides/auth/auth-smtp),
[Google](https://supabase.com/docs/guides/auth/social-login/auth-google),
[mesma pessoa, várias entradas](https://supabase.com/docs/guides/auth/auth-identity-linking),
[endereços de retorno](https://supabase.com/docs/guides/auth/redirect-urls).
