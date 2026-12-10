# Bookmarks

Aplicação web de estudo construída com Django. O projeto permite salvar imagens encontradas na internet, interagir com outros usuários e acompanhar atividades.

## Origem e licença

Este projeto foi desenvolvido a partir do conteúdo dos capítulos 4 a 7 de *Django 5 By Example*, de Antonio Melé (Packt).

- Projeto de referência: https://github.com/PacktPublishing/Django-5-by-example/tree/main/Chapter07
- Commit de referência: `dc916b22936ebaddc0a1bdbb8964f9f3420a7354`
- A licença MIT e os avisos de copyright da obra de referência foram mantidos em `LICENSE`.

Os PDFs do livro não fazem parte deste repositório.

## Funcionalidades

- Cadastro, login por usuário ou e-mail e recuperação de senha.
- Perfil de usuário com foto e data de nascimento.
- Autenticação Google por OAuth 2.0, quando configurada.
- Salvamento de imagens por formulário e bookmarklet.
- Miniaturas, curtidas e listagem paginada.
- Seguir usuários e visualizar atividades.
- Contagem de visualizações e ranking com Redis.

## Requisitos

- Python 3.12 ou superior compatível com as dependências fixadas.
- pip.
- Redis é opcional para iniciar a aplicação; sem ele, as páginas de imagem continuam disponíveis, mas os contadores e o ranking não são atualizados.
- Credenciais Google OAuth são opcionais.

## Instalação no Windows

Na pasta raiz do repositório, execute no PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python -m pip install -r requirements-lock.txt
Copy-Item .env.example bookmarks/.env
```

Edite `bookmarks/.env` antes de iniciar. Para desenvolvimento local, mantenha `DEBUG=True` e os hosts locais em `ALLOWED_HOSTS`. Gere uma chave secreta própria com:

```powershell
.\.venv\Scripts\python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Copie o valor gerado para `SECRET_KEY` em `bookmarks/.env`. Depois execute:

```powershell
.\.venv\Scripts\python bookmarks/manage.py migrate
.\.venv\Scripts\python bookmarks/manage.py createsuperuser
.\.venv\Scripts\python bookmarks/manage.py runserver
```

Acesse http://127.0.0.1:8000/account/.

Nunca utilize `DEBUG=True` ou uma chave de exemplo em produção. Configure também `ALLOWED_HOSTS` com os domínios reais.

## Redis

Para habilitar visualizações e ranking, inicie um Redis local. Com Docker instalado:

```powershell
docker run --name bookmarks-redis -p 127.0.0.1:6379:6379 -d redis:7
```

Configure `REDIS_HOST`, `REDIS_PORT` e `REDIS_DB` em `bookmarks/.env`. Se o serviço estiver indisponível, as páginas de imagem continuam funcionando sem os dados de ranking.

## Google OAuth e e-mail

Crie um cliente OAuth no Google e configure a origem e o endereço de retorno `/social-auth/complete/google-oauth2/`. Preencha `GOOGLE_OAUTH2_KEY` e `GOOGLE_OAUTH2_SECRET` em `bookmarks/.env`.

A recuperação de senha utiliza o backend de e-mail do console, adequado apenas ao desenvolvimento. Para envio real, configure um provedor de e-mail.

## Bookmarklet

O bookmarklet foi preparado para o ambiente local do projeto. Para utilizá-lo em páginas HTTPS, o servidor também precisa estar disponível por HTTPS. A configuração de domínio e certificado depende do ambiente em que a aplicação será executada.

## Testes e verificações

```powershell
.\.venv\Scripts\python bookmarks/manage.py check
.\.venv\Scripts\python bookmarks/manage.py test
```

Os testes usam banco temporário e simulam serviços externos quando necessário. A integração com Redis real, o login Google e o bookmarklet em domínios externos devem ser validados no ambiente de implantação.

## Estrutura

- `bookmarks/account`: contas, perfis e relações entre usuários.
- `bookmarks/images`: imagens, curtidas, listagem e ranking.
- `bookmarks/actions`: registro de atividades.
- `bookmarks/bookmarks`: configurações e rotas do Django.

## Antes de publicar

O projeto é uma aplicação didática e ainda exige configuração específica do ambiente de produção: HTTPS, chave secreta própria, hosts permitidos, serviço de e-mail, armazenamento de mídia, banco de dados e monitoramento. Não use as configurações locais como configuração de produção.
