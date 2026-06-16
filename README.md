# Sistema de Biblioteca em Flask

Este projeto é um sistema de gerenciamento de biblioteca desenvolvido com Flask, SQLAlchemy e Flask-Login.  
Ele permite cadastrar livros, membros e controlar empréstimos, com autenticação de usuários e diferenciação entre administradores e membros.

## Funcionalidades
- Cadastro, edição e exclusão de livros
- Cadastro e edição de membros
- Registro e devolução de empréstimos
- Dashboard com estatísticas da biblioteca
- Controle de acesso com login e permissões de administrador

## Instalação
1. Clone este repositório:
   git clone https://github.com/seu-usuario/biblioteca-flask.git

2. Entre na pasta do projeto:
   cd biblioteca-flask

3. Instale as dependências:
   pip install -r requirements.txt

4. Execute a aplicação:
   python app.py

## Usuário padrão
Ao iniciar o sistema pela primeira vez, é criado automaticamente um administrador:
- Email: admin@biblioteca.com
- Senha: admin123

## Tecnologias utilizadas
- Python
- Flask
- SQLAlchemy
- Flask-Login
- Flask-Migrate

## Próximos passos
- Implementar testes automatizados
- Melhorar interface com Bootstrap ou outro framework CSS
- Adicionar relatórios de uso da biblioteca
