# Ligar um conector com poucos toques

Usar sempre que faltar um conector (Cloudflare, Vercel ou Supabase). O usuário não deve procurar nada em
menus: ou ele toca em um botão na conversa, ou abre um link que já cai na página certa.

## 1. Pedir

Dizer em uma linha para que serve. Depois, o primeiro caminho disponível:

1. **Cartão na conversa:** se houver ferramenta para buscar ou sugerir conectores do diretório, usar com o
   nome do serviço. O Claude mostra o conector com o botão de conectar.
2. **Link direto:**

| Conector | Abrir |
| --- | --- |
| Cloudflare | https://claude.ai/directory/2d60210c-dd92-4be0-b09c-3662f10445c9 |
| Vercel | https://claude.ai/directory/7eb42afe-0087-4493-a105-da2b021d5c03 |
| Supabase | https://claude.ai/directory/11ca66fc-1e98-49d5-ab9b-7cb4672a8f10 |

Mensagem pronta, trocando o nome e o link:

> Para eu publicar por você, falta ligar o Cloudflare. Abra **[este link]**, toque em **Conectar**, entre na
> sua conta e aceite. Depois volte aqui e diga "liguei".

Se o link não abrir a página certa: claude.ai → Personalizar → Conectores → buscar o nome.

Um conector por vez, só o do destino escolhido. Nunca pedir chave, token ou senha no lugar do conector.

## 2. Orientar a autorização

- **Cloudflare:** aceitar o que já vem marcado, que é o mínimo. Quando faltar uma permissão, o Claude pede de
  novo: dizer antes qual é e para quê (*Workers Scripts* cria o projeto, *Workers CI* liga ao GitHub, *D1* cria
  o banco). Não orientar a marcar acesso total.
- **Vercel e Supabase:** escolher a conta ou organização do plano.
- Ferramentas que gravam: deixar pedindo aprovação.

## 3. Confirmar

Quando o usuário voltar, fazer uma consulta que só lê (por exemplo, listar as contas). Se o conector não
aparecer: tocar em **+** na caixa de mensagem → **Conectores** e ligar o nome dele. Se ainda não aparecer,
continuar em uma conversa nova e dizer onde parou.

## 4. Liberar o repositório para a hospedagem

É outra autorização, no GitHub, e precisa ser feita a cada repositório novo. Entregar o link e o nome exato:

| Hospedagem | Abrir |
| --- | --- |
| Cloudflare | https://github.com/apps/cloudflare-workers-and-pages/installations/new |
| Vercel | https://github.com/apps/vercel/installations/new |

> Abra **[este link]**, escolha a sua conta e, em **Repository access**, acrescente `NOME` sem tirar os que já
> estão lá. Toque em **Save** e volte aqui.

Fontes, conferir ao usar: [conectores no Claude](https://claude.com/docs/connectors/getting-started),
[sugestão de conectores](https://claude.com/docs/connectors/building/directory-vs-custom),
[link de instalação no GitHub](https://docs.github.com/en/apps/sharing-github-apps/sharing-your-github-app).
