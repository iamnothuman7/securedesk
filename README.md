# SecureDesk

**Tarefas e incidentes em um espaço pessoal, com controles de acesso verificáveis.**

Projeto demonstrativo de desenvolvimento full stack e engenharia de software. Une uma aplicação pequena e utilizável a testes de isolamento entre usuários, CSRF e exibição segura de conteúdo. O foco é tornar as decisões técnicas fáceis de examinar.

## O que funciona

- Cadastro, login e logout por sessão, com autenticação e senhas gerenciadas pelo Django.
- Criação, leitura, edição e exclusão de tarefas e incidentes da própria conta.
- Status, prioridade, prazo opcional e indicação de atraso.
- Busca por título/descrição, filtros combinados e paginação.
- Resumo de andamento calculado apenas sobre os registros do usuário autenticado.
- Interface em português, responsiva e funcional sem JavaScript; o JavaScript acrescenta contador de caracteres e estado de envio.
- Comando opcional para preencher uma conta existente com seis exemplos fictícios.

**Estado:** demonstração local. Não há serviço de produção publicado, conta de teste compartilhada ou integração com clientes.

## Executar localmente

Requisito recomendado: Python 3.12. A aplicação foi validada com Python 3.12.14, Django 5.2.19 e SQLite; as dependências estão fixadas em [requirements.txt](requirements.txt).

No diretório do projeto:

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 127.0.0.1:8000
~~~

No Windows, crie a venv com Python e ative o script Activate.ps1 da pasta .venv/Scripts antes dos mesmos comandos de instalação e execução.

Abra [http://127.0.0.1:8000](http://127.0.0.1:8000), clique em **Criar conta** e escolha seu próprio usuário e senha. Não existem credenciais pré-configuradas. O SQLite é criado localmente após a migração e é ignorado pelo Git.

Para experimentar o painel com dados fictícios, depois de criar sua conta:

~~~bash
python manage.py seed_demo --username SEU_USUARIO
~~~

O comando exige uma conta existente, não cria credenciais e não sobrescreve entradas de mesmo título. Executá-lo novamente não duplica os exemplos.

### Configuração

| Variável de ambiente | Comportamento |
| --- | --- |
| DJANGO_DEBUG | Padrão 1, exclusivo para desenvolvimento local. Use 0 somente após configurar a hospedagem. |
| DJANGO_SECRET_KEY | No modo local, se ausente, uma chave aleatória existe apenas na memória do processo. Em modo não debug, é obrigatória. |
| DJANGO_ALLOWED_HOSTS | Padrão: localhost, 127.0.0.1 e [::1]. Aceita hosts separados por vírgula. |
| DJANGO_TIME_ZONE | Padrão America/Fortaleza. Datas de exibição e cálculo de atrasos usam esse fuso. |
| SECUREDESK_DB_PATH | Caminho opcional para o arquivo SQLite. Padrão: db.sqlite3 na raiz. |

Uma nova chave aleatória invalida sessões anteriores ao reiniciar o servidor ou após o recarregamento automático. Para manter sessões entre processos, forneça uma chave própria pelo ambiente e proteja-a fora do repositório. A aplicação não carrega arquivos .env automaticamente.

## Controles implementados

| Risco | Decisão no código | Evidência |
| --- | --- | --- |
| Acesso a registros de outra conta | Consultas filtradas pelo dono, inclusive em detalhe, edição e exclusão; IDs alheios retornam 404. | Testes de IDOR e de contagem/listagem por usuário. |
| Forjar o dono de um registro | O campo owner não pertence ao formulário; a criação usa o usuário da sessão. | Testes de criação e edição com owner adulterado. |
| Requisições de alteração indevidas | Middleware CSRF e token em todos os formulários POST; GET de exclusão apenas confirma. | Testes com Client(enforce_csrf_checks=True), token ausente/inválido e origem externa. |
| Execução de conteúdo fornecido pelo usuário | Autoescape de templates, atributos entre aspas, conteúdo tratado como texto e JS sem inserção de HTML. | Testes de payload armazenado e refletido. |
| Entrada inválida | ModelForm com campos explícitos, limites de comprimento, escolhas restritas e validação de data. | Testes que verificam erro e ausência de alteração no banco. |
| Exposição por cache/embedding | Respostas autenticadas sem cache, CSP restrita a recursos locais e bloqueio de frames. | Teste dos cabeçalhos da resposta. |

Leia [o modelo de ameaças](docs/THREAT_MODEL.md) para contexto, fronteiras e limitações. Esses controles e testes não constituem auditoria, pentest ou certificação.

## Testes e verificação

~~~bash
python manage.py check
python manage.py makemigrations --check --dry-run
python manage.py test --verbosity 2
~~~

Os testes criam contas temporárias com senhas aleatórias e usam um banco de teste descartável. A suíte contém **28 testes**. O resultado efetivamente executado e os limites desta validação estão em [docs/VALIDATION.md](docs/VALIDATION.md).

## Estrutura e decisões

| Caminho | Responsabilidade |
| --- | --- |
| config/ | Configuração, rotas de autenticação e entrada WSGI. |
| desk/models.py | Registros, escolhas, índices e restrições de banco. |
| desk/forms.py | Validação de cadastro, filtros e edição. |
| desk/views.py | Casos de uso e autorização por dono. |
| desk/tests.py | Regressões funcionais e de segurança. |
| templates/ | Páginas renderizadas no servidor. |
| static/desk/ | CSS, JavaScript e ícone locais, sem CDN. |
| docs/ | Modelo de ameaças e evidências de validação. |

Templates renderizados no servidor mantêm o fluxo de sessão e CSRF pequeno. O SQLite facilita uma demonstração reproduzível sem serviços externos. O código usa ORM e não constrói SQL a partir de texto recebido.

## Limites e próximos passos

Não há limitação de tentativas de login, MFA, recuperação de senha por e-mail, trilha de auditoria, compartilhamento entre usuários, anexos ou integrações externas. O conteúdo do SQLite não é criptografado pela aplicação.

Antes de hospedar para terceiros, seriam necessários HTTPS, segredos persistentes protegidos, servidor de aplicação e arquivos estáticos configurados, revisão de hosts/proxy/HSTS, limitação de abuso, política de cadastro, backups, monitoramento e revisão de dependências. O servidor de desenvolvimento não é adequado para esse cenário.

## Referências e licença

- [Autenticação no Django 5.2](https://docs.djangoproject.com/en/5.2/topics/auth/default/)
- [Proteção CSRF](https://docs.djangoproject.com/en/5.2/howto/csrf/)
- [Segurança em templates e outras proteções](https://docs.djangoproject.com/en/5.2/topics/security/)
- [Ferramentas de teste](https://docs.djangoproject.com/en/5.2/topics/testing/tools/)
- [Versões suportadas do Django](https://www.djangoproject.com/download/)

A licença de redistribuição deste projeto ainda não foi definida. Django, asgiref e sqlparse mantêm suas próprias licenças e créditos; não são apresentados como código autoral deste repositório.
