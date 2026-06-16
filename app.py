import os
from flask import Flask, abort, render_template, redirect, url_for, request, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy import func
from functools import wraps
from flask_migrate import Migrate
from datetime import datetime, date

# ---------------- CONFIG ----------------
app = Flask(__name__)
app.config['SECRET_KEY'] = 'chave-secreta-facil'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///biblioteca.db'

db = SQLAlchemy(app)
migrate = Migrate(app, db)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Por favor, faça login para acessar esta página.'
login_manager.login_message_category = 'warning'

# ---------------- MODELS ----------------

class Usuario(UserMixin, db.Model):
    __tablename__ = 'usuarios'
    id = db.Column(db.Integer, primary_key=True)
    nome = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(150), unique=True, nullable=False)
    senha_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), default='membro')  # 'admin' ou 'membro'
    ativo = db.Column(db.Boolean, default=True)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)
    emprestimos = db.relationship('Emprestimo', backref='membro', lazy=True)

    def set_senha(self, senha):
        self.senha_hash = generate_password_hash(senha)

    def verificar_senha(self, senha):
        return check_password_hash(self.senha_hash, senha)

    def is_admin(self):
        return self.role == 'admin'


class Livro(db.Model):
    __tablename__ = 'livros'
    id = db.Column(db.Integer, primary_key=True)
    titulo = db.Column(db.String(200), nullable=False)
    autor = db.Column(db.String(150), nullable=False)
    isbn = db.Column(db.String(20), unique=True, nullable=True)
    editora = db.Column(db.String(100), nullable=True)
    ano_publicacao = db.Column(db.Integer, nullable=True)
    quantidade_total = db.Column(db.Integer, default=1)
    quantidade_disponivel = db.Column(db.Integer, default=1)
    criado_em = db.Column(db.DateTime, default=datetime.utcnow)
    emprestimos = db.relationship('Emprestimo', backref='livro', lazy=True)

    def disponivel(self):
        return self.quantidade_disponivel > 0


class Emprestimo(db.Model):
    __tablename__ = 'emprestimos'
    id = db.Column(db.Integer, primary_key=True)
    usuario_id = db.Column(db.Integer, db.ForeignKey('usuarios.id'), nullable=False)
    livro_id = db.Column(db.Integer, db.ForeignKey('livros.id'), nullable=False)
    data_emprestimo = db.Column(db.Date, default=date.today)
    data_devolucao_prevista = db.Column(db.Date, nullable=False)
    data_devolucao_real = db.Column(db.Date, nullable=True)
    status = db.Column(db.String(20), default='ativo')  # 'ativo', 'devolvido', 'atrasado'

    def esta_atrasado(self):
        if self.status == 'ativo' and self.data_devolucao_prevista < date.today():
            return True
        return False


# ---------------- HELPERS ----------------

@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated or not current_user.is_admin():
            abort(403)
        return f(*args, **kwargs)
    return decorated_function


# ---------------- ROTAS DE AUTENTICAÇÃO ----------------

@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    if request.method == 'POST':
        email = request.form.get('email')
        senha = request.form.get('senha')
        usuario = Usuario.query.filter_by(email=email).first()
        if usuario and usuario.verificar_senha(senha):
            login_user(usuario)
            flash('Login realizado com sucesso!', 'success')
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        flash('Email ou senha incorretos.', 'danger')
    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Você saiu do sistema.', 'info')
    return redirect(url_for('login'))


# ---------------- DASHBOARD ----------------

@app.route('/')
@login_required
def dashboard():
    total_livros = Livro.query.count()
    total_membros = Usuario.query.filter_by(role='membro').count()
    emprestimos_ativos = Emprestimo.query.filter_by(status='ativo').count()
    emprestimos_atrasados = sum(1 for e in Emprestimo.query.filter_by(status='ativo').all() if e.esta_atrasado())
    return render_template('dashboard.html',
        total_livros=total_livros,
        total_membros=total_membros,
        emprestimos_ativos=emprestimos_ativos,
        emprestimos_atrasados=emprestimos_atrasados
    )


# ---------------- LIVROS ----------------

@app.route('/livros')
@login_required
def listar_livros():
    livros = Livro.query.order_by(Livro.titulo).all()
    return render_template('livros/listar.html', livros=livros)


@app.route('/livros/novo', methods=['GET', 'POST'])
@login_required
@admin_required
def novo_livro():
    if request.method == 'POST':
        livro = Livro(
            titulo=request.form.get('titulo'),
            autor=request.form.get('autor'),
            isbn=request.form.get('isbn') or None,
            editora=request.form.get('editora') or None,
            ano_publicacao=request.form.get('ano_publicacao') or None,
            quantidade_total=int(request.form.get('quantidade', 1)),
            quantidade_disponivel=int(request.form.get('quantidade', 1))
        )
        db.session.add(livro)
        db.session.commit()
        flash('Livro cadastrado com sucesso!', 'success')
        return redirect(url_for('listar_livros'))
    return render_template('livros/form.html', livro=None)


@app.route('/livros/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_livro(id):
    livro = Livro.query.get_or_404(id)
    if request.method == 'POST':
        livro.titulo = request.form.get('titulo')
        livro.autor = request.form.get('autor')
        livro.isbn = request.form.get('isbn') or None
        livro.editora = request.form.get('editora') or None
        livro.ano_publicacao = request.form.get('ano_publicacao') or None
        db.session.commit()
        flash('Livro atualizado com sucesso!', 'success')
        return redirect(url_for('listar_livros'))
    return render_template('livros/form.html', livro=livro)


@app.route('/livros/<int:id>/excluir', methods=['POST'])
@login_required
@admin_required
def excluir_livro(id):
    livro = Livro.query.get_or_404(id)
    db.session.delete(livro)
    db.session.commit()
    flash('Livro excluído com sucesso!', 'success')
    return redirect(url_for('listar_livros'))


# ---------------- USUÁRIOS/MEMBROS ----------------

@app.route('/membros')
@login_required
@admin_required
def listar_membros():
    membros = Usuario.query.filter_by(role='membro').order_by(Usuario.nome).all()
    return render_template('membros/listar.html', membros=membros)


@app.route('/membros/novo', methods=['GET', 'POST'])
@login_required
@admin_required
def novo_membro():
    if request.method == 'POST':
        if Usuario.query.filter_by(email=request.form.get('email')).first():
            flash('Este email já está cadastrado.', 'danger')
            return redirect(url_for('novo_membro'))
        membro = Usuario(
            nome=request.form.get('nome'),
            email=request.form.get('email'),
            role='membro'
        )
        membro.set_senha(request.form.get('senha'))
        db.session.add(membro)
        db.session.commit()
        flash('Membro cadastrado com sucesso!', 'success')
        return redirect(url_for('listar_membros'))
    return render_template('membros/form.html', membro=None)


@app.route('/membros/<int:id>/editar', methods=['GET', 'POST'])
@login_required
@admin_required
def editar_membro(id):
    membro = Usuario.query.get_or_404(id)
    if request.method == 'POST':
        membro.nome = request.form.get('nome')
        membro.email = request.form.get('email')
        if request.form.get('senha'):
            membro.set_senha(request.form.get('senha'))
        db.session.commit()
        flash('Membro atualizado com sucesso!', 'success')
        return redirect(url_for('listar_membros'))
    return render_template('membros/form.html', membro=membro)


# ---------------- EMPRÉSTIMOS ----------------

@app.route('/emprestimos')
@login_required
def listar_emprestimos():
    if current_user.is_admin():
        emprestimos = Emprestimo.query.order_by(Emprestimo.data_emprestimo.desc()).all()
    else:
        emprestimos = Emprestimo.query.filter_by(usuario_id=current_user.id).order_by(Emprestimo.data_emprestimo.desc()).all()
    return render_template('emprestimos/listar.html', emprestimos=emprestimos)


@app.route('/emprestimos/novo', methods=['GET', 'POST'])
@login_required
@admin_required
def novo_emprestimo():
    if request.method == 'POST':
        livro = Livro.query.get_or_404(request.form.get('livro_id'))
        if not livro.disponivel():
            flash('Este livro não está disponível no momento.', 'danger')
            return redirect(url_for('novo_emprestimo'))
        emprestimo = Emprestimo(
            usuario_id=request.form.get('usuario_id'),
            livro_id=livro.id,
            data_devolucao_prevista=datetime.strptime(request.form.get('data_devolucao'), '%Y-%m-%d').date()
        )
        livro.quantidade_disponivel -= 1
        db.session.add(emprestimo)
        db.session.commit()
        flash('Empréstimo registrado com sucesso!', 'success')
        return redirect(url_for('listar_emprestimos'))
    livros = Livro.query.filter(Livro.quantidade_disponivel > 0).order_by(Livro.titulo).all()
    membros = Usuario.query.filter_by(role='membro', ativo=True).order_by(Usuario.nome).all()
    return render_template('emprestimos/form.html', livros=livros, membros=membros)


@app.route('/emprestimos/<int:id>/devolver', methods=['POST'])
@login_required
@admin_required
def devolver_livro(id):
    emprestimo = Emprestimo.query.get_or_404(id)
    emprestimo.data_devolucao_real = date.today()
    emprestimo.status = 'devolvido'
    emprestimo.livro.quantidade_disponivel += 1
    db.session.commit()
    flash('Devolução registrada com sucesso!', 'success')
    return redirect(url_for('listar_emprestimos'))


# ---------------- INICIALIZAÇÃO ----------------

def criar_admin():
    """Cria um admin padrão se não existir nenhum usuário."""
    if not Usuario.query.filter_by(role='admin').first():
        admin = Usuario(nome='Administrador', email='admin@biblioteca.com', role='admin')
        admin.set_senha('admin123')
        db.session.add(admin)
        db.session.commit()
        print('Admin criado: admin@biblioteca.com / admin123')


with app.app_context():
    db.create_all()
    criar_admin()


if __name__ == '__main__':
    app.run(debug=True)