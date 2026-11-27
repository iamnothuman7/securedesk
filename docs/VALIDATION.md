# Validação executada

Data: 27/11/2026. Ambiente de desenvolvimento local com dependências instaladas em venv isolada.

| Componente | Versão observada |
| --- | --- |
| Python | 3.12.14 |
| Django | 5.2.19 |
| SQLite | 3.53.1 |
| asgiref | 3.13.0 |
| sqlparse | 0.6.1 |

## Resultados

| Comando | Resultado observado |
| --- | --- |
| python manage.py check | System check identified no issues (0 silenced). Código 0. |
| python manage.py makemigrations --check --dry-run | No changes detected. Código 0. |
| python manage.py test --verbosity 2 | 28 testes passaram em 2,325 segundos. Código 0. |

Trecho da saída real:

~~~text
----------------------------------------------------------------------
Ran 28 tests in 2.325s

OK
Destroying test database for alias 'default' ('file:memorydb_default?mode=memory&cache=shared')...
 OK
System check identified no issues (0 silenced).
~~~

A saída completa está em [test-output.txt](test-output.txt).

O servidor local também foi iniciado e consultado por HTTP: a página de login, o CSS, o JavaScript e o ícone responderam 200 com os tipos de conteúdo esperados. Essa conferência verifica a disponibilidade dos recursos; não substitui renderização visual.

## O que a suíte verifica

- Bloqueio de usuários anônimos e autenticação real de credenciais.
- Cadastro com hash nativo, senha inválida, usuário duplicado e conta inativa.
- Logout somente via POST e rejeição de redirecionamento externo.
- Listagem, contadores e busca limitados ao usuário.
- IDOR em leitura, edição e exclusão; tentativas não alteram o registro alheio.
- Manipulação do campo owner ignorada em criação/edição.
- Criação, edição, confirmação de exclusão, filtros combinados e paginação.
- Entradas inválidas sem gravação no banco.
- CSRF obrigatório, token válido, token ausente/inválido e origem externa, com enforce_csrf_checks habilitado.
- Escape de texto armazenado e refletido, inclusive em atributos.
- Cabeçalhos de cache, frames, tipo de conteúdo e CSP.
- Seed fictício idempotente, sem criação de contas.

## Limite da verificação visual

A automação de navegador não foi executada até o fluxo da aplicação: o ambiente tinha Playwright, mas não tinha um binário Chromium utilizável. O executável do sistema apontava para um arquivo ausente e a tentativa de download isolado do Chromium recebeu HTTP 403.

Não foram geradas capturas nem foi declarado sucesso em testes visuais ou de ponta a ponta no navegador. Os templates foram renderizados nos testes do Django; o layout responsivo e o JavaScript ainda precisam de conferência visual em um navegador disponível.

## Interpretação

Os resultados comprovam apenas os comportamentos exercitados nesta versão e ambiente. Não representam auditoria, pentest, teste de carga, revisão completa de acessibilidade ou validação de hospedagem pública.
