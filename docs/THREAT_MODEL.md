# Modelo de ameaças — SecureDesk

## Escopo e ativos

Demonstração local, com contas individuais e sem organizações, compartilhamento ou API pública. Os ativos são as sessões, hashes de senha e registros pessoais de tarefas/incidentes. O navegador envia formulários ao Django, que acessa um SQLite local.

As fronteiras de confiança são: navegador → servidor; usuário autenticado → registros de outros usuários; servidor → arquivo de banco. Nenhum valor enviado pelo navegador decide a identidade do dono de um item.

## Ameaças e respostas

| Cenário | Controle presente | Limite |
| --- | --- | --- |
| Usuário A adivinha o ID de B | O objeto é procurado dentro do queryset de A. Detalhe, edição e exclusão retornam 404 para um ID alheio. | Permissões de equipe e administração não fazem parte do produto. |
| Um POST envia outro owner | Owner está fora do ModelForm e é atribuído a partir da sessão na criação. | Alterações diretas por operadores com acesso ao banco não são controladas pela aplicação. |
| Site externo tenta alterar dados pela sessão | Middleware CSRF, token em formulários, validação de origem e métodos HTTP. | CSRF não protege contra comprometimento da sessão ou execução de scripts no mesmo domínio. |
| Texto contém marcação/script | Templates com autoescape, atributos entre aspas e texto simples; CSP restringe recursos ao próprio domínio. | Não há editor de HTML. Adicionar rich text exigiria um novo desenho de sanitização. |
| Campos manipulados ultrapassam o esperado | Comprimentos, enums e datas validados no servidor; restrições de escolhas também no banco. | Não há quotas por conta nem proteção completa contra negação de serviço. |
| Senhas ou sessão são expostas | Hashing e validação nativos; cookies HttpOnly/SameSite; respostas pessoais com no-store. | Em desenvolvimento local, HTTP não protege tráfego contra observação de rede. A sessão não usa MFA. |
| Tentativas automatizadas de login | Validação nativa das credenciais e mensagens genéricas de autenticação. | Não há rate limiting/bloqueio. Hospedagem pública exigiria controle de abuso e política de cadastro. |
| Arquivo SQLite é copiado | Banco e arquivos de ambiente são ignorados pelo Git; nenhum banco acompanha o projeto. | O conteúdo não é criptografado. Permissões de sistema, backups e segredos dependem da operação. |

## Decisões de minimização

- Não coletar e-mail, nome completo, telefone ou dados de clientes.
- Não aceitar upload, conteúdo HTML, URLs para busca externa ou comandos do usuário.
- Não incluir conta padrão, senha compartilhada ou segredo estático.
- Usar exemplos fictícios somente quando o operador solicita.

## Evidência e risco residual

A suíte testa as fronteiras de autorização, alterações sem CSRF, origem indevida, validação, escape de conteúdo e o funcionamento dos fluxos. Testes não demonstram ausência de vulnerabilidades. Não foram realizados auditoria independente, pentest, teste de carga, revisão de infraestrutura ou certificação.

Mudanças em compartilhamento, autenticação, uploads, HTML ou hospedagem precisam de revisão deste modelo.
